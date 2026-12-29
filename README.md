# Conversational Robot Avatar

## Overview

For my [MSc dissertation](docs/dissertation-public.pdf) I built a virtual robot that looks like me and can hold a spoken conversation. The face is a 3D model made from photos of my own head. It runs on Furhat's virtual robot, and ChatGPT writes the replies.

![The finished avatar on Furhat's virtual robot](docs/images/avatar-final.png)

No physical robot was available, so everything here ran in Furhat's desktop software. The dissertation was awarded a Distinction by the University of Kent in 2024.

## Approach

**Part 1 — Building the face.** I took six photos of my head from different angles, fitted a 3D mesh to them in Blender and exported the skin as an image.

**Part 2 — Testing expressions.** I moved the model into Unity and used Apple's ARKit face shapes to check that it could blink, smile and frown.

**Part 3 — Fitting it to the robot.** The skin had to be reshaped to match Furhat's face. It took five versions before the eyes and mouth lined up.

**Part 4 — Conversation.** I started with a scripted chat with gestures, then connected ChatGPT by text box and by microphone.

| Plain model | With skin |
|---|---|
| ![Plain model](docs/images/model-plain.png) | ![Textured model](docs/images/model-textured.png) |

## Key Results

- The finished avatar ran Furhat's built-in gestures, including smiling, angry and sad faces, shown below.
- It answered open questions by text and by voice.
- I judged the results by eye. There was no user study, and I didn't measure response times.

| Smiling | Angry | Sad |
|---|---|---|
| ![Avatar smiling](docs/images/big-smile.png) | ![Avatar looking angry](docs/images/express-anger.png) | ![Avatar looking sad](docs/images/express-sad.png) |

## What I Fixed In 2026

I went back to the code two years later and found three problems:

- **It had no memory.** Each question was sent on its own, so it couldn't remember your name.
- **It smiled at bad news.** Saying "not good" matched the word "good".
- **It reacted to the wrong thing.** Gestures came from your question, not its own answer.

`src/avatar_chat.py` fixes all three, with tests. I tested it with a simulated robot, not in Furhat's software.

## Limitations

- Large mouth movements look wrong because the model has no inside to its mouth.
- Poor lighting in the photos shows up as uneven skin colour.
- Background noise makes speech recognition less reliable.
- Gestures still come from a keyword list, so they miss tone and sarcasm.

## Tech Stack

Python · Furhat SDK · OpenAI API · Blender · Unity · ARKit · Blockly

## Reproduce

You don't need a robot. The chat runs in your terminal, using OpenAI or a free local model. You need Python 3.10 or later and Git. These commands are for PowerShell.

```powershell
git clone https://github.com/1Robert1Business1/Conversational-Robot-Avatar.git
cd Conversational-Robot-Avatar
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

With an OpenAI key:

```powershell
$env:OPENAI_API_KEY = "your-key"
python src\avatar_chat.py --model MODEL_NAME
```

With a free local model, such as one running in Ollama:

```powershell
$env:OPENAI_API_KEY = "local"
$env:OPENAI_BASE_URL = "http://localhost:11434/v1"
python src\avatar_chat.py --model MODEL_NAME
```

Type `stop` to finish. Add `--robot furhat` to use Furhat's virtual robot, if you have its software.

Run the tests:

```powershell
python -m pytest
```

## Structure

- `src/avatar_chat.py`: the fixed chat script
- `tests/`: tests using a fake robot
- `notebooks/`: the original 2024 notebooks
- `blockly/`: the scripted conversation, made in Furhat's block editor
- `config/`: the settings that apply my face to the virtual robot
- `docs/`: the dissertation and pictures

## Note

Photos of my face are removed from the public dissertation. I also tried the face-building steps on two stock photos, which aren't included because of their licence. Figures 1 to 7 in the dissertation come from other sources and belong to their owners. Figure 4 and its caption are from Rosalie Yu's [Photographic Knitting Club](https://knittingclub.rosalieyu.com/photogrammetry). The MIT licence covers the code only, not the dissertation, the pictures or my likeness.
