# Social Link Reader

Ask a question about an Instagram post, carousel or Reel, a Threads post, a YouTube video or a Short. Get a short answer in chat, with a clear explanation of what the agent could see or hear.

**Read-only.** No account actions, transcript exports or audio files. Recording is off by default. Every system audio sample requires your separate approval.

## Install in Codex

### Quick install with the Skills CLI

From the project where you want to use the skill, run this command with [Node.js and npm](https://nodejs.org/) installed.

```sh
npx skills add Otto-Ngan/social-link-reader --skill social-link-reader --agent codex
```

Review the source and installation location before confirming. For Claude Code, replace `--agent codex` with `--agent claude-code`. If you already have a customized copy, compare it before replacing anything.

The [Skills CLI](https://skills.sh/docs/cli) reports public skill installations to skills.sh by default. For a specific release, use the manual steps below with that release's source ZIP.

### Manual installation

1. Open the [latest release](https://github.com/Otto-Ngan/social-link-reader/releases/latest), download **Source code (zip)** and unzip it. If you already have this source tree, start at step 2.
2. Open the `skills/` directory next to this README. Review the [instructions](skills/social-link-reader/SKILL.md), [audio rules](skills/social-link-reader/references/system-audio.md) and [optional preview script](skills/social-link-reader/scripts/preview.py).
3. Copy the **inner** `social-link-reader` folder, including its subfolders, to one location below. Create the parent folders if needed. If a copy already exists, compare it before replacing anything.

| Where to use it | Final location of the main file |
| --- | --- |
| All projects on Windows | `%USERPROFILE%\.agents\skills\social-link-reader\SKILL.md` |
| All projects on macOS or Linux | `~/.agents/skills/social-link-reader/SKILL.md` |
| Only this project | `.agents/skills/social-link-reader/SKILL.md` under the project root |

**Check the installation.** Open a new Codex chat and type `$social-link-reader`. If it is missing, check the folder layout and restart Codex. See [Codex skill locations](https://learn.chatgpt.com/docs/build-skills).

### Alternative for GitHub CLI users

If your [GitHub CLI supports skill installation](https://cli.github.com/manual/gh_skill_install), open a terminal in the folder containing this README and run this command instead of copying the folder manually.

```sh
gh skill install . social-link-reader --from-local --agent codex --scope user
```

## Try it

Replace `<link>` with a public video URL.

```text
$social-link-reader What happens around 0:10 in this video? <link>
```

Try asking which step the creator demonstrates, what changes between two slides, or what the speaker means. For an audio-only answer, ask "What does the speaker mean? Use only the original audio. Skip recording." If the sound is unavailable, the agent should say so.

If your agent selects the skill automatically, you can paste a link by itself. The skill follows your language preference or the language of your question. A bare link with no language preference gets a one- or two-sentence summary in English.

## Claude Code and other hosts

To install manually in [Claude Code](https://code.claude.com/docs/en/skills), copy the same inner folder to `~/.claude/skills/social-link-reader/` and try `/social-link-reader` followed by a question and link. This layout is documented by Anthropic. End-to-end playback in Claude Code is unverified.

The skill relies on tools provided by the host. Installing it locally does not change ChatGPT settings or add a browser, video player or recording permission. Without those tools, the agent may have access only to a preview, captions or selected frames.

## Privacy and limitations

- The agent stops at sign-in requirements, access challenges and blocked posts. Opening a public page may count as a view.
- Direct analysis of the requested media comes first. Before any system audio capture, the agent must identify the video, time range, duration and cleanup plan. Other apps may be audible, so pause them first.
- Each approval covers **one start attempt, up to 15 seconds**. A shorter approved limit takes priority. Every retry or new segment needs fresh approval. The agent must leave the microphone, volume and mute settings alone.
- The agent must skip capture if private analysis or safe cleanup is unavailable. These are instructions for the agent. They cannot isolate other apps at the operating system level.

## Optional preview tool and tests

The Python 3.10+ helper uses the standard library. Its `--resolve` mode validates URLs offline. Preview mode requests public metadata over HTTPS from the supported site. For YouTube this is limited to the title and channel via the official oEmbed service. The helper cannot play video or record audio.

Run the offline tests from the repository root.

```sh
python -I -B tests/test_preview.py -v
```

[MIT license](LICENSE)
