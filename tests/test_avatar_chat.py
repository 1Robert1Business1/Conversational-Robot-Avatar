import sys
from pathlib import Path
from types import SimpleNamespace

import openai
import pytest
from swagger_client.rest import ApiException

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import avatar_chat as ac


class FakeRobot:
    def __init__(self, *heard):
        self.heard = [*heard, "stop"]
        self.said = []
        self.gestures = []

    def listen(self):
        return self.heard.pop(0)

    def say(self, text):
        self.said.append(text)

    def gesture(self, name):
        self.gestures.append(name)


class FakeClient:
    """Gives the listed replies in order. An exception in the list is raised."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.sent = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, model, messages):
        self.sent.append([m["content"] for m in messages])
        reply = self.replies.pop(0) if self.replies else "Okay."
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])


def talk(client, *heard):
    robot = FakeRobot(*heard)
    ac.run(robot, ac.Chat(client, "test-model"))
    return robot


def test_remembers_earlier_messages():
    client = FakeClient("Hi Robert.")
    talk(client, "My name is Robert", "What is my name?")
    assert client.sent[1][1:] == ["My name is Robert", "Hi Robert.", "What is my name?"]


def test_keeps_only_the_last_ten_exchanges():
    client = FakeClient()
    talk(client, *[f"question {n}" for n in range(1, 14)])
    last = client.sent[12]
    assert len(last) == 22  # system message, 10 exchanges, new question
    assert last[0] == ac.SYSTEM["content"]
    assert last[1] == "question 3"
    assert last[-1] == "question 13"


@pytest.mark.parametrize(
    "reply, gesture",
    [
        ("That is good news", "Smile"),
        ("That is not good", None),
        ("That isn't very good", None),
        ("That isn\u2019t good", None),
        ("I was never happy there", None),
        ("Don't be sad", None),
        ("Don't be sad, that is good", "Smile"),
        ("I know the answer", None),
        ("The goods arrived", None),
        ("Goodbye", "Wink"),
        ("Not good, sorry", "BrowFrown"),
    ],
)
def test_gesture_for_reply(reply, gesture):
    assert ac.choose_gesture(reply) == gesture


def test_gesture_follows_the_reply_not_the_question():
    robot = talk(FakeClient("Here is some good news."), "I am sad")
    assert robot.gestures == ["Smile"]


def test_failed_call_is_not_remembered():
    client = FakeClient(openai.OpenAIError("down"), "Hello.")
    robot = talk(client, "first", "second")
    assert ac.APOLOGY in robot.said
    assert client.sent[1][1:] == ["second"]


def chat_reply(**fields):
    return SimpleNamespace(choices=[SimpleNamespace(**fields)])


@pytest.mark.parametrize(
    "response",
    [
        "<html>Welcome</html>",
        [],
        SimpleNamespace(choices=[]),
        SimpleNamespace(choices=None),
        chat_reply(message=None),
        chat_reply(message=SimpleNamespace(content=None)),
        ValueError("not JSON"),
    ],
)
def test_unexpected_response_gets_an_apology_and_the_chat_goes_on(response):
    client = FakeClient()
    answers = [response, chat_reply(message=SimpleNamespace(content="Hello."))]

    def create(model, messages):
        client.sent.append([m["content"] for m in messages])
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    client.chat.completions.create = create
    robot = talk(client, "first", "second")
    assert robot.said[1:] == [ac.APOLOGY, "Hello.", "Goodbye!"]
    assert client.sent[1][1:] == ["second"]


class RefusingFurhat:
    """Stands in for the Furhat library and refuses the named action."""

    def __init__(self, refuses):
        self.refuses = refuses
        self.heard = ["hello", "stop"]
        self.said = []

    def act(self, action):
        if action == self.refuses:
            raise ApiException(status=500, reason="Refused")

    def listen(self):
        self.act("listen")
        return SimpleNamespace(message=self.heard.pop(0))

    def say(self, text, blocking):
        self.act("say")
        self.said.append(text)

    def gesture(self, name):
        self.act("gesture")


def talk_through_furhat(monkeypatch, furhat):
    monkeypatch.setenv("OPENAI_API_KEY", "any")
    monkeypatch.setattr("furhat_remote_api.FurhatRemoteAPI", lambda host: furhat)
    monkeypatch.setattr(ac.openai, "OpenAI", lambda: FakeClient("That is good news."))
    ac.main(["--model", "any", "--robot", "furhat"])


def test_refused_gesture_is_skipped(monkeypatch):
    furhat = RefusingFurhat("gesture")
    talk_through_furhat(monkeypatch, furhat)
    assert furhat.said[1:] == ["That is good news.", "Goodbye!"]


@pytest.mark.parametrize("action", ["say", "listen"])
def test_other_furhat_errors_exit_with_one_line(monkeypatch, action):
    with pytest.raises(SystemExit) as stop:
        talk_through_furhat(monkeypatch, RefusingFurhat(action))
    assert "Furhat stopped the chat" in str(stop.value) and "\n" not in str(stop.value)


def test_silence_is_ignored_and_stop_ends_the_chat():
    client = FakeClient()
    robot = talk(client, "", "  ", "Don't stop talking")
    assert len(client.sent) == 1
    assert robot.said[-1] == "Goodbye!"


def test_missing_key_exits_with_one_line(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(SystemExit) as stop:
        ac.main(["--model", "any"])
    assert "OPENAI_API_KEY" in str(stop.value) and "\n" not in str(stop.value)


def test_furhat_not_running_exits_with_one_line(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "any")
    with pytest.raises(SystemExit) as stop:
        ac.main(["--model", "any", "--robot", "furhat", "--host", "127.0.0.1"])
    assert "Can't reach Furhat" in str(stop.value) and "\n" not in str(stop.value)
