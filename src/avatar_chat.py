"""Chat with the avatar, in a terminal or through Furhat's virtual robot."""

import argparse
import logging
import os
import re
import sys

import openai
from swagger_client.rest import ApiException  # comes with furhat-remote-api
from urllib3.exceptions import HTTPError

GESTURES = {
    "happy": "BigSmile",
    "good": "Smile",
    "sad": "ExpressSad",
    "angry": "ExpressAnger",
    "fear": "ExpressFear",
    "surprised": "Surprise",
    "confused": "Thoughtful",
    "hello": "Nod",
    "bye": "Wink",
    "goodbye": "Wink",
    "thanks": "Nod",
    "sorry": "BrowFrown",
}
STOP_WORDS = {"exit", "quit", "stop"}
MAX_EXCHANGES = 10
SYSTEM = {
    "role": "system",
    "content": "You are a friendly robot talking out loud. Answer in one to three short sentences, "
    "with no lists or formatting.",
}
APOLOGY = "Sorry, I couldn't get an answer just then. Please try again."


class ConsoleRobot:
    def listen(self):
        return input("You: ")

    def say(self, text):
        print(f"Avatar: {text}")

    def gesture(self, name):
        print(f"[{name}]")


class FurhatRobot:
    def __init__(self, host):
        from furhat_remote_api import FurhatRemoteAPI

        self.furhat = FurhatRemoteAPI(host)
        logging.getLogger("urllib3").setLevel(logging.ERROR)  # hide its retry warnings

    def listen(self):
        return self.furhat.listen().message or ""

    def say(self, text):
        self.furhat.say(text=text, blocking=True)

    def gesture(self, name):
        try:
            self.furhat.gesture(name=name)
        except ApiException as error:
            print(f"Furhat skipped the {name} gesture: {error.reason}", file=sys.stderr)


def choose_gesture(reply):
    """Return the gesture for the first keyword in the robot's own reply, or None."""
    for clause in re.split(r"[.,;:!?]", reply.lower().replace("\u2019", "'")):
        words = re.findall(r"[a-z']+", clause)
        for i, word in enumerate(words):
            before = words[max(0, i - 2) : i]
            negated = any(w in ("not", "never") or w.endswith("n't") for w in before)
            if word in GESTURES and not negated:
                return GESTURES[word]
    return None


class Chat:
    def __init__(self, client, model):
        self.client = client
        self.model = model
        self.history = []

    def ask(self, question):
        """Return the reply, or None if the call failed. Failed exchanges are not remembered."""
        user = {"role": "user", "content": question}
        try:
            response = self.client.chat.completions.create(
                model=self.model, messages=[SYSTEM, *self.history, user]
            )
            reply = (response.choices[0].message.content or "").strip()
        except openai.OpenAIError as error:
            print(f"Chat service error: {error}", file=sys.stderr)
            return None
        except (AttributeError, IndexError, TypeError, ValueError):
            # For example a web page, because OPENAI_BASE_URL points at the wrong address.
            print("The chat service sent something that isn't a chat reply. Check its address.", file=sys.stderr)
            return None
        if not reply:
            return None
        self.history += [user, {"role": "assistant", "content": reply}]
        self.history = self.history[-2 * MAX_EXCHANGES :]
        return reply


def run(robot, chat):
    robot.say("Hello! What would you like to talk about?")
    while True:
        question = robot.listen().strip()
        if not question:
            continue
        if question.lower().rstrip(".!") in STOP_WORDS:
            robot.say("Goodbye!")
            return
        reply = chat.ask(question)
        if reply is None:
            robot.say(APOLOGY)
            continue
        gesture = choose_gesture(reply)
        if gesture:
            robot.gesture(gesture)
        robot.say(reply)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--robot", choices=["console", "furhat"], default="console")
    parser.add_argument("--model", required=True, help="model name, for OpenAI or a local server")
    parser.add_argument("--host", default="localhost", help="address of the Furhat robot")
    args = parser.parse_args(argv)

    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("Set OPENAI_API_KEY first. For a local model, any value works.")

    # The client also reads OPENAI_BASE_URL, which is how a local model is used.
    chat = Chat(openai.OpenAI(), args.model)
    robot = ConsoleRobot() if args.robot == "console" else FurhatRobot(args.host)
    try:
        run(robot, chat)
    except (KeyboardInterrupt, EOFError):
        print()
    except HTTPError:
        sys.exit(f"Can't reach Furhat at {args.host}. Is it running?")
    except ApiException as error:
        sys.exit(f"Furhat stopped the chat with an error: {error.reason}")


if __name__ == "__main__":
    main()
