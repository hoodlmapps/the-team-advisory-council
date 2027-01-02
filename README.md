# THE TEAM — a personal AI advisory council

**Version 0.10 (public beta) · tested on Windows 11 · Windows 10 and Mac untested**

Type a question once. Several AI advisors from different companies answer it independently. They can rebut or debate each other, and then a judge writes one brief covering:

- the bottom line
- where they agree
- where they split, and who has the stronger case
- what to verify before you act

THE TEAM runs on your computer and keeps your projects and briefs there. The thinking doesn't happen on your computer: every question goes to the AI companies you've switched on, under their own privacy terms. Read [What leaves your computer](#what-leaves-your-computer) before you use it for anything sensitive.

Created by **Bryan C. Hood**. Released under the [MIT License](LICENSE). This is an independent project, not affiliated with or endorsed by OpenAI, Anthropic, Google or xAI. Product names belong to their owners.

---

## What it does

- **Five advisor roles across four AI companies:** ChatGPT, Claude, Gemini, Grok, and a Researcher. The Researcher uses the same Gemini model as the Gemini seat, plus Google Search, and cites its sources. Because Gemini and the Researcher share a model, they can share mistakes.
- **It uses plans you already have.** ChatGPT, Claude and Grok run through each company's official command-line tool, signed in with your own subscription. Those runs count against your plan's usage limits. Gemini and the Researcher use a Gemini API key. On Google's paid tier that's billed per use; Google also offers a free tier with different data-use terms (see below).
- **Grok is switched off by default.** Its tool runs with access THE TEAM can't restrict. See [Turning on Grok](#turning-on-grok).
- **Four modes:**

  | Mode | Who answers | After the answers |
  | --- | --- | --- |
  | Quick | ChatGPT and Claude | — |
  | Standard | ChatGPT, Claude, Gemini and Grok | — |
  | War Room | All five | One rebuttal round |
  | Debate | All five | Up to three rounds, ending early once every debater holds its position |

  Grok is listed but stays off until you turn it on. The table below explains who takes part in rebuttals and debates.
- **A judge that sees letters, not names.** Before any rebuttal or judging, advisors are relabeled "Advisor A, B, C." Real names come back only in your copy. The judge is always Claude or Gemini, and it may also be one of the advisors. A judge can still recognize a writing style, including its own.
- **Projects and briefs.** Each topic keeps its own instructions and history, and every run is saved as a Markdown brief.
- **Attachments.** The console reads the text of PDFs and of Word, Excel and PowerPoint files (.docx, .xlsx, .pptx) on your computer, then sends it to the advisors. Photos and scanned pages are sent to Gemini to be read. The old .doc, .xls and .ppt formats aren't supported. The limit is 15 MB per file.
- **More:** second opinions, follow-ups, copy and print, dictation, and a text size setting for each device.
- **Phone access (optional).** It runs over your own private Tailscale network and is off until you set it up.

Open the console and choose **Projects → How THE TEAM works** for the full plain-English guide.

## What leaves your computer

ChatGPT and Grok work through command-line tools that can read files on your computer. Claude runs with its tools switched off, and Gemini is called as a web service that only returns text and has no access to your files. So by default, ChatGPT and Grok get less:

| What | Claude, Gemini, Researcher | ChatGPT, Grok (by default) |
| --- | --- | --- |
| The question you type | Yes | Yes |
| Your about-me file and the project's instructions | Yes | Yes |
| Text from attachments | Yes | No. They sit out runs that have attachments |
| Earlier briefs used as project memory or follow-up context | Yes | No |
| Other advisors' answers (rebuttals and debate) | Yes | No. They sit out those rounds |
| Acting as judge (reads every answer) | Yes | Never |

Two tick boxes let you lift these limits for material you trust:

- **Share attachments with ChatGPT and Grok** gives them that run's files, and any earlier verdict.
- **Let ChatGPT and Grok debate** gives them the other advisors' text.

Don't tick either box for material you didn't write or don't trust: a document from a stranger, or a debate that includes the Researcher's web results. Booby-trapped text could tell a tool that can read your files to go looking.

**Pasting counts too.** Text you paste into the question box goes to every advisor in the run, ChatGPT and Grok included. Don't paste an email, web page or document you don't trust into a question ChatGPT or Grok will answer; attach it instead, so they sit it out.

Leaving the defaults alone has a side effect. In War Room and Debate, the rebuttals and debate are carried by Claude, Gemini and the Researcher, and two of those three use the same Gemini model.

Also keep in mind:

- **Free-tier data use.** Google may use prompts sent with a free-tier Gemini key to improve its products. The paid tier is treated differently. Consumer ChatGPT, Claude and Grok plans have their own training settings, too. Check each company's current terms and your account settings.
- **Grok's command line.** Grok receives its prompt on the command line, so other programs running under your Windows account can see it. Prompts longer than about 30,000 characters are skipped for Grok.
- **Your files on this computer.** Briefs, project notes and the spending ledger are saved as plain files in this folder. Anyone who can sign in to your Windows account can read them. Don't install THE TEAM in a folder that OneDrive or another cloud service syncs, unless you want those files in the cloud.
- **Don't share a used folder.** Once you've used THE TEAM, never zip this folder, upload it or attach it to a support request. It holds your questions, background and phone PIN files.

## Safety design, and its limits

- **File-access check.** Before ChatGPT or Grok is used, the console puts a fake secret next to the tool's working folder and checks that it doesn't leak. ChatGPT and Grok must pass three times, and the check repeats every 7 days. Claude, which runs with its tools switched off, is checked once every 30 days. A pass means the fake secret didn't leak in those runs. It doesn't prove the tool can't read other files. For strong separation, use a separate Windows account or a virtual machine.
- **Sign-in checks.** API keys are removed from the environment before ChatGPT, Claude and Grok run, so the tools can't quietly switch to an API key you've stored on this computer. Before each call, ChatGPT and Claude are also checked for a subscription sign-in. Grok's tool has no such check.
- **Runs only on this computer.** The console accepts requests only from this computer, uses a new random token each time it starts, and loads no web code from the internet. (Setup does download the AI companies' installers.) Anyone using this computer, under any Windows account, can open the console while it's running.
- **Phone access** needs your Tailscale network, a PIN of at least 6 digits, and your own Tailscale identity. Too many wrong PINs locks it out. Other people on your Tailscale network can reach the PIN screen.

## Your accounts are at risk

THE TEAM runs each company's official tool under your own sign-in. The companies set the rules for how their plans may be used, they change those rules, and they can limit or suspend accounts. A War Room or Debate run uses a noticeable slice of a plan's usage limits.

- **Claude.** Anthropic's [legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance) (read December 30, 2026) sets these rules:
  - Plan sign-ins are for ordinary use of Claude Code, and the advertised usage limits assume ordinary individual use.
  - Developers building products are told to use API keys. Third-party developers may not offer Claude sign-in inside their own apps, or route requests through users' Free, Pro, Max or Ultra plans on their behalf.
  - The page also says this doesn't stop a user from signing in to the unmodified Claude Code program with their own plan.

  THE TEAM runs the official program on your computer. You sign in through Anthropic's own screen, and THE TEAM never sees or stores your sign-in. It does keep API keys away from the program so your plan can't quietly switch to API billing. Whether all of this counts as ordinary use is Anthropic's call, and Anthropic says it may enforce without notice. If you can't risk the account, don't connect it.
- **ChatGPT and Grok.** Both companies document non-interactive use of their tools. That isn't the same as permission for every plan or every use, so check their current terms.
- **Sharing the console.** Phone access is for the plan holder. Letting family use your console means they're using your plans.

## Turning on Grok

Grok's command-line tool runs with its normal tool access, and THE TEAM can't yet restrict it. It may be able to read or change files and run commands on this computer. The file-access check and the default limits (no attachments, no other advisors' text, never the judge) reduce the risk; they don't remove it. Grok's prompt is also passed on the command line, where other programs on the computer can see it. Because its tools aren't restricted, Grok could also read files your account can open, including a Mac's saved key file.

If you accept that:

1. Close the console.
2. Open `team_config.json` in Notepad.
3. Under `"Grok"`, change `"enabled": false` to `"enabled": true`. Keep the comma.
4. Run **Check Team.bat** (Check Team.command on a Mac). Grok has to pass the file-access check before it's used, and if it fails, THE TEAM keeps it blocked. Passing doesn't mean Grok is restricted; it only means the fake secret didn't leak.

Turn it back off the same way. If you're unsure what this means, leave Grok off. THE TEAM works fine without it.

## Add your own advisor (advanced, experimental)

You aren't limited to the five built-in seats. Any service that offers an API in one of the formats THE TEAM speaks can become an advisor: OpenAI's format (`"api_style": "responses"`), the OpenAI-compatible chat format most other companies use (`"chat"`), Anthropic's (`"anthropic"`) or Google's (`"gemini"`).

1. Close the console. Make a copy of `team_config.json` first, so you can put it back if something goes wrong, then open it in Notepad.
2. Inside `"team"`, add an entry like one of the examples below. Keep the commas between entries.
3. If the service uses a key, add it as a Windows user variable with the name you put in `"key_env"`, the same way as the Gemini key. On a Mac, run **Save a Key.command** and give it the name you put in `"key_env"`.
4. Run **Check Team.bat**. The new advisor should show [ok]. If it reports a typo in `team_config.json`, it gives the line number; fix that line, or put your copy back. [ok] means the advisor answered a short test question, not that every model handles long council questions well.
5. To include it in a mode, add its name to that mode's `"members"` list. You can also just tick it for a single question in the console.

THE TEAM doesn't give advisors added this way any access to your files. They receive the text of each question you ask them, plus anything that mode sends: attachments' text, and in rebuttals and debates, the other advisors' answers. The provider handles that text under its own privacy terms. An advisor you add can be the judge if you pick it, and a judge sees every answer, so choose one you trust. The console never picks one automatically; if your judge is missing, it falls back only to Claude or Gemini. The prices in the examples are placeholders, used only for the console's estimates; replace them with the provider's real prices.

**Example: OpenRouter** (one key for models from many companies). Copy a model ID from openrouter.ai/models. It looks like `company/model-name`, not the display name on the page.

```json
"OpenRouter": {
  "via": "api", "role": "a second opinion from a different model family.",
  "api_style": "chat", "url": "https://openrouter.ai/api/v1/chat/completions",
  "key_env": "OPENROUTER_API_KEY", "model": "PASTE-A-MODEL-ID-HERE",
  "price_in_per_m": 1.0, "price_out_per_m": 3.0, "est_output_tokens": 3000,
  "isolated": true
}
```

**Example: Ollama** (free open models that run on your own PC). Install Ollama, download a model in it, and keep Ollama running whenever you use this advisor. With a downloaded model, your questions are processed on this PC. Ollama also offers cloud models, which run on Ollama's servers; don't choose one of those if you want your questions to stay here. Small local models can struggle with long council questions, so don't make one your judge.

```json
"Local": {
  "via": "api", "role": "a private, offline perspective.",
  "api_style": "chat", "url": "http://localhost:11434/v1/chat/completions",
  "no_key": true, "model": "PASTE-THE-OLLAMA-MODEL-NAME",
  "price_in_per_m": 0, "price_out_per_m": 0, "est_output_tokens": 2000,
  "isolated": true
}
```

These two examples were written from each provider's documentation (December 2026) but haven't been run against the live services yet. If Check Team shows an error for one of them, please report it on the repository's Issues page. A built-in **Add advisor** screen is planned for version 1.0.

## Requirements

- Windows 11, or a Mac running macOS 13 or newer. Windows 10 and Macs should work but are untested; Mac users, see [Install on a Mac](#install-on-a-mac-untested).
- Python 3.11 or newer. Setup installs it on Windows, and on a Mac walks you through python.org's installer.
- At least one paid plan, and preferably two or more:
  - ChatGPT: a plan that includes Codex.
  - Claude: a paid Claude plan.
  - Grok: a plan that includes Grok Build. Off by default; see [Turning on Grok](#turning-on-grok).
  - Gemini: an API key from Google AI Studio. A free key runs the Gemini seat, but the Researcher's Google Search needs a paid key (tested December 2026).

  Free accounts won't work with the command-line tools. Plan names change, so check each company's current plan page.
- For phone access: a free Tailscale account, with Tailscale installed and signed in on both the computer and the phone.

## Install

1. Download **[TheTeam-Windows.zip](https://github.com/hoodlmapps/the-team-advisory-council/releases/download/v0.10.0/TheTeam-Windows.zip)**. It's also listed under **Assets** on the [releases page](https://github.com/hoodlmapps/the-team-advisory-council/releases).
2. Right-click the downloaded file and choose **Extract All**. Windows may put the files one folder deeper than you expect, such as `TheTeam\TheTeam`. That's fine: use the folder that contains `Setup.bat`. Extract it to a folder in your user folder, such as `C:\Users\YourName\TheTeam`. Avoid Desktop and Documents, which OneDrive often syncs. Don't run anything from inside the zip.
3. Windows may warn you about files from the internet. Continue only if you downloaded the zip from the official repository page.
4. Double-click **Setup.bat**. It lists exactly what it will download, then asks about each advisor's tool. When it finishes, it shows a READY, SKIPPED or NOT FOUND line for each one.
5. Optional, for Gemini and the Researcher:
   1. Create a key at aistudio.google.com.
   2. Press **Start**, type `environment variables`, and open **Edit environment variables for your account**.
   3. Under *User variables*, click **New**. For the name, type `GEMINI_API_KEY`, and for the value, paste your key. Click **OK**.
   4. Close any open THE TEAM windows.

   Never paste the key into a chat, an email or a file.
6. Double-click **Sign In.bat**. Answer Y for each plan you have. Your browser opens so you can sign in with the company directly; choose the **subscription** sign-in, not an API key. When the sign-ins are done, it checks the whole team. Advisors you skipped show as not set up, which is expected.
7. Optional: open `Knowledge\about_me.md` in Notepad and add a little background. **Everything in that file is sent to every AI company you use, with every question.**
8. Double-click **Team Console.bat**. Your browser opens the console, and the first time, it asks your name. **Keep the black window open.** Closing it shuts the console down.
9. Try a first question: *"I have 30 minutes each morning to learn something new. Compare three approaches and recommend one."* The brief appears on the right and is saved under `Projects`.
10. Optional: if you want phone access, run **Set Up Phone Access.bat**.

If you have only some of the advisors, pick them for each question in the console. The console skips any advisor that isn't set up and says so in the brief. A judge needs Claude or Gemini. Without either one, you'll get the answers but no verdict.

## Install on a Mac (untested)

The Mac version uses the same program with Mac launchers (`.command` files) in place of the `.bat` files. It has been checked on Linux but **not yet run on a real Mac**, so treat it as a preview. If you try it, please report what happened on the Issues page, good or bad.

Finder may hide the end of file names, so `Setup.command` can appear as just **Setup**.

1. **Download.** Get **[TheTeam-Mac.zip](https://github.com/hoodlmapps/the-team-advisory-council/releases/download/v0.10.0/TheTeam-Mac.zip)**. It's also listed under **Assets** on the [releases page](https://github.com/hoodlmapps/the-team-advisory-council/releases). Safari usually unzips it for you in Downloads; with another browser, double-click the zip. The folder is named `TheTeam`.
2. **Move it to your Home folder.** In Finder, choose **Go → Home** (Shift-Cmd-H) and drag the folder there. Desktop and Documents also work, but if iCloud syncs them, it can move files out from under THE TEAM while it runs.
3. **Run Setup the first time from Terminal.** Don't double-click it yet: macOS blocks downloaded scripts until Setup clears the flag. (If you already double-clicked and macOS warned you, choose **Done**, not Move to Trash.)
   1. Open **Terminal**: press Cmd-Space, type `Terminal`, press Return.
   2. Type `bash` and a space. Don't press Return yet.
   3. Drag **Setup.command** from the folder into the Terminal window, then press Return.

   If macOS asks whether Terminal may access a folder, choose **Allow**. Setup asks questions you answer by typing **y** or **n** and pressing Return. If Python 3.11 or newer is missing, it opens python.org; install Python there, then come back to Terminal. It also asks before installing Python's web certificates, which Gemini needs. When it's done, the other `.command` files can be double-clicked.
4. **Sign in.** Double-click **Sign In.command**. Answer y for each plan you have, and sign in with the **subscription**, not an API key. It can also save a Gemini key: paste it when asked. Nothing appears as you paste, which is normal. Never paste the key into a chat or an email.
5. Optional: open `Knowledge/about_me.md` in TextEdit and add a little background. **Everything in that file is sent to every AI company you use, with every question.**
6. **Start it.** Double-click **Team Console.command**. The console opens in Chrome or Edge as its own window if you have one, otherwise in your default browser. **Keep the Terminal window open** (you can minimize it). Closing it shuts the console down and stops any advisor still working.
7. Optional: **Set Up Phone Access.command** sets up phone access through Tailscale. On a Mac it doesn't change sleep settings or add itself to start-up; it tells you where to do both in System Settings. Phone access stops while the Mac sleeps, including when a laptop's lid is closed.

### Where a Mac keeps your keys

API keys go in `.theteam_keys` in your Home folder. It's a plain text file that only your Mac account can open. THE TEAM reads it itself and never passes it to the AI tools, installers or browser. Programs you run under your own account could still read it, and that includes Grok's tools if you turn Grok on.

- **Change or add a key:** run **Sign In.command** (Gemini) or **Save a Key.command** (any key name, such as one for an advisor you added). Don't edit the file by hand unless you have to.
- **See the file:** files starting with a dot are hidden. In Finder, press Cmd-Shift-Period in your Home folder to show them.

### Editing settings on a Mac

To edit `team_config.json`, open it in TextEdit and first turn off **Edit → Substitutions → Smart Quotes**. Curly quotes break the file. If the file shows formatting choices, choose **Format → Make Plain Text**.

### Updating on a Mac

**Don't drag the new folder onto the old one and choose Replace.** Finder's Replace deletes the old folder, including your settings, projects and briefs. Instead:

1. Close the console's Terminal window.
2. Unzip the new version somewhere else, such as Downloads.
3. Open the new folder, select everything inside it (Cmd-A), and drag it into your THE TEAM folder. When Finder asks, choose **Replace** for those files. That replaces the program files only; your own files aren't in the download, so they stay. These are `Knowledge`, `Projects`, `Ledger`, `Workspace`, `team_config.json` and the phone files.
4. Run Setup from Terminal again (step 3 above), because the new files carry the download flag again.

Your keys live outside the folder, so updates never touch them.

### Removing from a Mac

Delete the folder. Then delete the key file: in Terminal, type `rm ~/.theteam_keys` and press Return. Then follow the Windows steps under [Updating, backing up and removing](#updating-backing-up-and-removing) to sign out of each tool, revoke keys and turn off Tailscale Serve.

On a Mac, the rest of this README applies with these swaps: `.command` for `.bat`, and TextEdit (with Smart Quotes off) for Notepad.

## Costs

The console estimates the API cost of each run before it starts:

- Runs estimated under $0.75 start without asking.
- Anything above that asks first.
- The default limits are $3 per question and $25 per month.

Every run is recorded in a ledger. You can change the limits in `team_config.json`; edit it in Notepad, and keep the commas and quote marks intact.

These are estimates, based on the prices written in the settings file. Your bill comes from each company and can differ. The estimates don't count:

- **Researcher searches.** Google Search costs extra once the monthly free allowance runs out.
- **Subscription runs.** These use your plans' usage limits, not dollars, unless your plan bills for overage.

## Updating, backing up and removing

- **Update:**
  1. Close the console window.
  2. Extract the new zip somewhere temporary. Everything is inside one folder named `TheTeam`.
  3. Open that inner folder, select everything in it, and copy it into your THE TEAM folder (the one with `Setup.bat`). Choose **Replace the files in the destination**.

  Your own files aren't in the zip, so they're kept: `Knowledge`, `Projects`, `Ledger`, `Workspace`, `team_config.json` and the phone files. New settings arrive in `team_config.example.json` and aren't merged into your own settings automatically.
- **Back up:** copy the `Knowledge`, `Projects` and `Ledger` folders and `team_config.json`.
- **Remove:**
  1. Delete the folder.
  2. Sign out of each tool. Each company's documentation explains how.
  3. Delete the `GEMINI_API_KEY` variable, and revoke the key in Google AI Studio.
  4. If you set up phone access, turn off Tailscale Serve. If you chose start-at-sign-in, delete `THE TEAM background.bat` from your Startup folder.

## Files

| File | Purpose |
| --- | --- |
| `Setup.bat` | Installs Python and the advisor tools you choose |
| `Sign In.bat` | Signs in to each tool, then checks the team |
| `Team Console.bat` | Starts the console. **This is the one you'll use day to day** |
| `Check Team.bat` | Re-checks every advisor. Run it after a tool updates |
| `Set Up Phone Access.bat` | Optional phone access over Tailscale |
| `Spending.bat` | Shows this month's spending |
| `Run the Team.bat` | Command-line version, for advanced use |
| `*.command`, `macos/env.sh` | The same launchers for a Mac, plus `Save a Key.command` for saving API keys |
| `team.py`, `console.py`, `console.html`, `extract.py` | The program |
| `team_config.example.json` | Factory settings. Copied to `team_config.json`, your own settings, on first run |
| `static/about.html` | The built-in guide |
| `tests/`, `.github/workflows/mac-test.yml` | Automated Mac checks that GitHub runs on its own Mac machines after each upload, using fake keys only |

## Known limits of this beta

- The command-line tools change often, and an update can break an advisor until THE TEAM is adjusted. Run **Check Team.bat** after any tool updates.
- The model names in the settings file were current in December 2026 and will age. Gemini and the Researcher will fail if Google retires their model.
- It has been tested on Windows 11 only. Windows 10 and Macs should work but are untested.
- Grok is off by default, and when you turn it on, THE TEAM doesn't restrict its tools. It also gets its prompt on the command line; prompts over about 30,000 characters skip Grok.

## Reporting a problem

Open an issue on the repository. **Never include your keys, `team_config.json`, your about-me file, briefs or screenshots with personal details.** If it's a security problem, use the repository's private vulnerability reporting instead of a public issue.

## License and credit

THE TEAM was conceived and created by **Bryan C. Hood**, and built with the help of Claude (Anthropic). It is released under the MIT License: you may use, change, share or sell it, as long as the copyright and license notice stay with it. If you build something from it, a visible credit to the original project would be appreciated, but it isn't required. Bundled libraries keep their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
