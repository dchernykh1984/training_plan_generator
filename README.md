# training-plan-generator

CLI tool for uploading structured workout plans to training services.

## Download a ready-made app

Every release ships portable builds, so there is nothing to install and no
Python, uv or git needed. Pick the file for your platform from the
[latest release](https://github.com/dchernykh1984/training_plan_generator/releases/latest):

| Platform | File |
| --- | --- |
| Windows (Intel/AMD) | `training-plan-generator-windows-x64.exe` |
| Windows (ARM) | `training-plan-generator-windows-arm64.exe` |
| macOS (Apple Silicon) | `training-plan-generator-macos-arm64.zip` |
| Linux (Intel/AMD) | `training-plan-generator-linux-x86_64` |
| Linux (ARM64) | `training-plan-generator-linux-aarch64` |

The builds are not code-signed, so every system needs a one-off nudge before the
first launch. Each step below is done once per download, not on every start.

### macOS

Only Apple Silicon (M1 and newer) is supported - there is no Intel build.

Unpack the archive, which holds `TrainingPlanGenerator.app`, then clear the
quarantine flag that macOS puts on downloaded files:

```bash
xattr -dr com.apple.quarantine "/path/to/TrainingPlanGenerator.app"
```

After that the app opens with a normal double-click. Without it macOS refuses to
start the app, because it is unsigned.

The flag stays cleared. Copying or moving the app on the same Mac keeps it clear,
so there is no need to repeat this for every copy. It only comes back when the app
arrives from outside again: a fresh download, AirDrop, or unpacking a
newly downloaded archive.

Rather not use a terminal? Ctrl-click the app, choose **Open**, then **Open**
again in the dialog. macOS 15 Sequoia dropped that shortcut - there, go to System
Settings -> Privacy & Security, scroll down to the notice about the blocked app
and press **Open Anyway**.

### Windows

Run the `.exe` directly. SmartScreen warns that the publisher is unknown: choose
**More info**, then **Run anyway**.

### Linux

Make the file executable and run it:

```bash
chmod +x training-plan-generator-linux-x86_64
./training-plan-generator-linux-x86_64
```

On ARM64 the file is `training-plan-generator-linux-aarch64` instead.

This is a GUI application, so it needs a graphical session. If it fails to start
with an error about missing Qt libraries, install them:

```bash
sudo apt-get install -y libgl1 libegl1 libglib2.0-0 libdbus-1-3 \
  libfontconfig1 libxkbcommon0
```

### Where to keep it

Settings are stored under your home directory in `~/.config/training-plan-generator/`, so the program
itself can live anywhere - including `/Applications` on macOS.


## Setup

### 1. Download the project

Install Git if you don't have it:

- **macOS:** `brew install git`
- **Linux (Ubuntu / Debian):** `sudo apt install git`
- **Windows:** download from [git-scm.com](https://git-scm.com/downloads) and run the installer

Then clone the repository:

```bash
git clone https://github.com/dchernykh1984/training_plan_generator.git
cd training_plan_generator
```

All subsequent commands should be run from the `training_plan_generator` folder.

### 2. Install Python 3.14

This project requires **Python 3.14**; `uv` installs a matching interpreter automatically, but you can also install it yourself as shown below.

**macOS**

```bash
brew install python@3.14
```

If you don't have Homebrew yet, install it first from [brew.sh](https://brew.sh).

**Linux (Ubuntu / Debian)**

The system `python3` package is usually not 3.14. Install it via the deadsnakes PPA:

```bash
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt update
sudo apt install python3.14 python3.14-venv
```

**Windows**

Download the **Python 3.14** installer from [python.org/downloads](https://www.python.org/downloads/) and run it. On the first screen, check **"Add Python to PATH"** before clicking Install.

Verify the installation in a terminal:

- **macOS / Linux:** `python3.14 --version`
- **Windows:** `py -3.14 --version`

The output should start with `Python 3.14`.

### 3. Install uv

**macOS / Linux**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows**

Open **PowerShell** and run:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Restart your terminal afterwards so `uv` is on your `PATH`.

### 4. Create virtual environment and install dependencies

```bash
uv sync
```

### 5. Set up pre-commit hooks

```bash
uv run pre-commit install
uv run pre-commit install --hook-type commit-msg
```

After that pre-commit hooks will run automatically on every commit.

To run all checks manually across all files:

```bash
uv run pre-commit run --all-files
```

## Usage

### Templates

Ready-to-edit starting points in the `templates/` folder:

| File | Description |
|---|---|
| [`templates/workout_garmin.json`](templates/workout_garmin.json) | Workout plan template (warmup, repeat block, cooldown; all target types) |
| [`templates/credentials.json`](templates/credentials.json) | JSON credentials file template for Garmin Connect, intervals.icu and a cycling-site site |
| [`templates/keepass_entry.md`](templates/keepass_entry.md) | Guide for setting up the KeePass entry (Title, URL, Username, Password) |

### Graphical interface

Launch the GUI:

```bash
uv run training-plan-generator-gui
```

On Linux the Qt runtime needs a few system libraries; install them once if the GUI
fails to start with a `libEGL.so.1` error:

```bash
sudo apt install libegl1 libgl1 libxkbcommon0 libdbus-1-3
```

The window has two tabs:

- **Credentials** - add, edit and delete accounts. Each entry is either **manual**
  (login and password stored locally) or **KeePass** (only the path to the `.kdbx`
  file is stored). For KeePass entries the first field is the **Title** searched for
  in the database, not a free-form label - it must match the entry's Title exactly,
  so the dialog relabels it accordingly. **Test** checks the selected credential
  without uploading: for KeePass it asks for the master password, opens the
  database and reports whether an entry with that Title exists.
- **Upload** - pick a plan file, then build a table of **upload targets**. Each row
  is one destination: a connector plus one of the credentials from the Credentials
  tab. A connector that writes files (`zwift`, `erg-file`, `fit-file`) takes a
  folder instead of a credential; `cycling-site` also takes an optional **Member
  id** - a coach's mentored member, whose Training the workouts go to. Pressing
  **Upload** sends *every workout in the file* to *every target in the table*;
  progress and warnings appear in the log pane below the button.

Double-clicking a row in either table opens it for editing.

There is no workout picker - the whole file is always uploaded. To upload a subset,
put those workouts in their own file.

Credentials, targets and the last-used plan path live in
`~/.config/training-plan-generator/` (`credentials.json`, `targets.json`,
`config.json`). **The KeePass master password is never written to disk** - it is
requested when an upload starts, held in memory for that run only, and discarded
when the run ends. If several targets read from the same `.kdbx` file, the password
is asked once per upload rather than once per target.

### Command-line upload

Copy and fill in the templates, then run:

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector garmin \
  --credentials-provider json \
  --creds-json templates/credentials.json
```

Or with KeePass (see [`templates/keepass_entry.md`](templates/keepass_entry.md) for entry setup):

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector garmin \
  --credentials-provider keepass \
  --creds-keepass /path/to/database.kdbx
```

The KeePass master password is read from `--keepass-password`, the `KEEPASS_PASSWORD`
environment variable, or prompted interactively.

To upload to [intervals.icu](https://intervals.icu) instead, pass `--connector intervals`
(the credential entry is described in the intervals.icu notes under
[JSON plan format](#json-plan-format)):

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector intervals \
  --credentials-provider json \
  --creds-json templates/credentials.json
```

To put workouts into your Training on a
[cycling-site](https://github.com/dchernykh1984/cycling-site) site, such as
universalbicycle.team, pass `--connector cycling-site` with the site's address; a coach
adds `--member ID` to plan the Training of a member they mentor (see the cycling-site
notes under [JSON plan format](#json-plan-format)):

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector cycling-site \
  --site-url https://universalbicycle.team \
  --credentials-provider json \
  --creds-json templates/credentials.json
```

[Zwift](https://www.zwift.com) needs no credentials: `--connector zwift` writes each
workout as a `.zwo` file into Zwift's custom workouts folder on this computer (see the
Zwift notes under [JSON plan format](#json-plan-format)). Pass `--output-dir PATH` to
write the files somewhere else, e.g. to import them into another app:

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector zwift
```

For apps that import workout files by hand, `--connector erg-file --output-dir PATH`
writes `.erg` files that TrainerRoad, ROUVY, Xert and Golden Cheetah import, and
`--connector fit-file --output-dir PATH` writes FIT workout files for bike computers
and watches (see the ERG and FIT notes under [JSON plan format](#json-plan-format)).

Use `--login` to select a specific account when the credentials store has more than one
entry for the same service:

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector garmin \
  --credentials-provider keepass \
  --creds-keepass /path/to/database.kdbx \
  --login your@email.com
```

### JSON plan format

A plan file contains either a **single workout** or a **list of workouts**. Every
workout in the file is uploaded - there is no way to select just one, so split the
file if you need a subset.

**Single workout** (a JSON object):

```json
{
  "name": "Morning Ride",
  "sport": "cycling",
  "steps": [...]
}
```

**Several workouts** (a JSON array of those same objects):

```json
[
  {
    "name": "Morning Ride",
    "sport": "cycling",
    "steps": [...]
  },
  {
    "name": "Evening Run",
    "sport": "running",
    "steps": [...]
  }
]
```

The two forms are interchangeable everywhere: a single object behaves exactly like a
one-element array. Both the CLI and the GUI log in once and then upload each workout
in order. If one workout fails the rest are still attempted, and the CLI exits with
status 1 to report the partial failure.

Workout names need not be unique, but the cache writes one file per name, so
identical names overwrite each other in `logs/workouts/`.

See [`templates/workout_garmin.json`](templates/workout_garmin.json) for a ready-to-edit example.

**Plan-level fields**

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | yes | Workout name |
| `sport` | string | yes | `cycling`, `running`, or `swimming` |
| `description` | string | no | Free-text description; surfaces in the Garmin and intervals.icu payloads |
| `ftp_watts` | integer | no | Athlete's FTP in watts (positive) |
| `estimated_tss` | number | no | Estimated Training Stress Score (&gt;= 0) |
| `date` | string | no | Day to put the workout on, `YYYY-MM-DD`; see the connector notes for what each service does with it |
| `indoor` | boolean | no | `true` for an indoor (trainer) workout, default `false`; passed on by intervals.icu, where Zwift takes only indoor workouts |

**Step fields**

| Field | Type | Default | Description |
|---|---|---|---|
| `type` | string | - | `warmup`, `cooldown`, `interval`, `rest`, or `repeat` |
| `name` | string | `""` | Optional step label; appears as `stepDescription` in Garmin and as the step text in intervals.icu |
| `duration_type` | string | `"time"` | `time`, `distance`, or `open` |
| `duration_seconds` | integer | - | Seconds when `time`; **meters** when `distance`; absent/null when `open` |

**Duration types**

- `time` - step ends after the given number of seconds.
- `distance` - step ends after the given number of **meters** (field name `duration_seconds` is reused).
- `open` - step ends on manual lap-button press; `duration_seconds` must be absent or null.

**Targets**

Supported target types: `power` (watts), `heart_rate` (bpm), `cadence` (rpm).
Each step accepts 0-3 targets (at most one per type).

Valid value ranges:

| Target | Min | Max |
|---|---|---|
| `power` | 0 | 2500 W |
| `heart_rate` | 20 | 250 bpm |
| `cadence` | 0 | 220 rpm |

**Garmin-specific notes**

- Garmin Connect supports at most 2 targets per step. Target priority is
  `power` > `heart_rate` > `cadence`. When a step has 3 targets the lowest-priority
  one is dropped and a warning is written to the run log.
- `repeat` steps may not be nested (maximum nesting depth is 1).
- If the total expanded step count exceeds 50, a warning is written to the run log
  and the upload is still attempted.
- A plan with a `date` is added to the workout library and also scheduled on that
  day of the Garmin Connect calendar, which the watch syncs. Uploading it again adds
  another copy to both, so delete the old one in Garmin Connect first.

**intervals.icu notes**

- Authentication uses a personal API key: open intervals.icu **Settings**, scroll to
  **Developer Settings** and generate one. Store the key as the credential's
  password ("Password / Token" in the GUI); the login is only a label for picking
  the account, e.g. your e-mail. As with Garmin, the CLI looks the entry up by
  service (JSON) or Title (KeePass) `intervals` and a URL containing `intervals`,
  such as `https://intervals.icu`.
- A plan with a `date` goes on the intervals.icu calendar on that day. From there
  intervals.icu sends it on to the services connected under **Settings** ->
  **Connections** with "Upload planned workouts" on (Garmin, Zwift, Wahoo, COROS,
  Suunto and others), usually for the next 7 days. Zwift only takes workouts marked
  `"indoor": true`. Uploading the same workout name for the same day again updates
  that calendar entry instead of adding a second one; two workouts of one name on
  one day in the same file stay two entries.
- A plan without a `date` is added to the workout library of the key's owner, in a
  folder named **Training Plan Generator** that is created on the first such upload.
- Each workout is sent in the intervals.icu workout text format, so it stays
  editable in the workout builder. Power, cadence, time, distance, repeats and step
  names map one to one; the step type becomes the step intensity.
- The workout text has no absolute heart-rate targets (only % of max or threshold
  HR), so a `heart_rate` target is kept in the step text, e.g.
  `Active Recovery HR 110-130 bpm`, and a warning is written to the run log.
- intervals.icu needs a duration for every step: an `open` step is planned as 5
  minutes and marked "press lap", so the device waits for the lap button.

**Zwift notes**

- Zwift's workout API is open to partners only (intervals.icu is one), but Zwift
  also reads custom workouts from `Documents/Zwift/Workouts/<your Zwift ID>` on the
  computer it runs on and syncs them to your account on the next start. The
  connector finds that folder itself when there is exactly one Zwift ID in it;
  otherwise choose the folder. Other apps that import `.zwo` files (MyWhoosh,
  ROUVY, Xert, intervals.icu) can use the same files.
- Only `cycling` plans become Zwift workouts; other sports fail with an error.
- Zwift sets power as a share of FTP, so power targets need the plan's `ftp_watts`;
  without it they become free-ride steps and a warning is written to the run log.
  Zwift holds one power and one cadence per step, so a range becomes its middle.
- Zwift has no heart-rate targets, so a `heart_rate` target is kept in the step
  text, and repeats are written out step by step, up to 1000 steps in all.
- Zwift steps are always timed: an `open` or `distance` step becomes a 5-minute
  step, with a warning.
- The file is named after the workout, prefixed with the plan's `date` if it has
  one, e.g. `2026-11-20_3x8_cycling_intervals.zwo`; writing the same workout again
  replaces the file. A second workout of the same name and day in one file gets a
  `_2` suffix.

**ERG file notes**

- An `.erg` file is the ride's power in watts over time, so it needs no FTP. It goes
  to a folder you choose, named like the Zwift files, and is then imported in the
  app (TrainerRoad: Workout Creator; ROUVY and Xert: workout import).
- Only `cycling` plans become ERG files; other sports fail with an error.
- The format holds only power: step names, cadence and heart rate are left out, a
  power range becomes its middle and a step without a power target is set to 0 W,
  each with a warning. Open and distance steps become 5-minute steps, as for Zwift.

**FIT file notes**

- A FIT workout file keeps the whole plan: every sport, time, distance and open
  steps, repeats, step names and power, heart-rate and cadence ranges in absolute
  units. Like Garmin Connect it takes 2 targets per step (`power` > `heart_rate` >
  `cadence`) and drops a third with a warning.
- Copy the file to a device over USB, e.g. into `Garmin/NewFiles` on a Garmin, or
  import it into an app that reads FIT workouts. Files are named like the Zwift
  ones.

**cycling-site notes**

- Authentication uses the site's personal API token: on the site open your profile's
  **API access** card and press **Generate token** (it needs a confirmed e-mail).
  Store the token as the credential's password; the login is only a label. The CLI
  looks the entry up by service (JSON) or Title (KeePass) `cycling-site` and a URL
  containing the site's host, e.g. `https://universalbicycle.team`; in the GUI the
  credential's URL is the site's address, and a KeePass entry is found by its host.
  The token goes only to the site its account was kept for: the stored URL's host
  must be the site's own.
- The site's address is `https://` and its host; an address copied from one of its
  pages (`https://universalbicycle.team/ru/`) works too. Plain `http://` is only for
  a site on this computer, where the token crosses no network.
- The site takes the plan as this tool reads it -- step types and names, time,
  distance and open steps, power, heart-rate and cadence ranges, repeats, the
  description and the day -- within its own limits: power 1-3000 W, cadence 20-200
  rpm, heart rate 20-250 bpm, distance steps of 10 m to 200 km, a block repeated up
  to 100 times, at most 500 steps and 6 hours a workout once its blocks are laid
  out, step names of up to 80 characters, workout names of up to 120, descriptions
  of up to 5000, and 1000 workouts a member. A workout past them is refused with the
  reason. Only
  `cycling` plans are taken; `ftp_watts`, `estimated_tss` and `indoor` stay here.
- A plan with a `date` lands on that day of your Training; sending a workout of the
  same name for the same day again replaces it. Of two such workouts in one file the
  second is not sent, and the run says so. A plan without a `date` is added to the
  undated ones.
- A coach puts workouts into the Training of a member they mentor with their own
  token and the member's id (`--member ID`, or **Member id** on the GUI's target):
  the number after `?member=` in the address of the member's Training page. The site
  refuses a member the coach does not mentor.
- The site's virtual ride rides the workouts, and from Training the member sends them
  on to intervals.icu.

### Adapter warning/fallback contract

Adapters return warnings in `AdapterResult.warnings` rather than raising exceptions
when they encounter unsupported optional parameters:

- Unsupported target type -&gt; target skipped, warning added.
- Unsupported `duration_type` -&gt; fallback applied, warning added.
- Service limit exceeded (e.g. step count) -&gt; upload still attempted, warning added.

A plan the format cannot hold at all (a sport other than cycling for Zwift or ERG,
or more than 1000 steps once repeats are written out) raises `ValueError`: the CLI
and the GUI report that workout as failed and go on with the others.

Warnings are printed to stdout and written to the run log by the CLI.

### JSON credentials file format

See [`templates/credentials.json`](templates/credentials.json).

### Cache and log

Uploaded workouts and the execution log are stored under the cache directory
(default: `./logs` in the current working directory):

```
logs/
  workouts/
    <slug>.garmin.json          Garmin payload
    <slug>.intervals.json       intervals.icu payload
    <slug>.zwift.json           Zwift payload (the .zwo text and its name)
    <slug>.erg-file.json        ERG payload (the .erg text and its name)
    <slug>.fit-file.json        FIT payload (the file in base64 and its name)
    <slug>.cycling-site.json    cycling-site payload (the plan file's own workout)
    <slug>.source.json          original source plan JSON
  training_plan_generator.log   append log across all runs
```

Override the cache directory with `--cache-dir PATH`.

### Extending the tool

Adding a new connector requires a payload adapter, a connector, and two registry
entries; adding a credential provider requires a provider/factory and one registry
entry. No changes to CLI, cache, or orchestration are needed in either case:

- **New connector:** implement `PayloadAdapter` (workout plan -> service JSON) in
  `app/adapters/` and `WorkoutConnector` (auth + upload) in `app/connectors/`, then
  add both to `CONNECTORS` / `PAYLOAD_ADAPTERS` in `app/connectors/registry.py` and
  the name to `CONNECTOR_TYPES` in `app/gui/config_store.py`. A connector that
  writes files subclasses `FolderConnector` instead; its adapter returns the file
  as `{"name", "content"}` (or `"content_base64"` for binary files).
  A connector that needs more than a credential - `cycling-site`'s site address and
  member - also takes its own options in `app/cli.py` and fields on the GUI's
  `UploadTarget`.
- **New credential provider:** implement `CredentialProvider` and
  `CredentialProviderFactory` in `app/credentials/`, add the factory instance to
  `PROVIDER_FACTORIES` in `app/credentials/registry.py`. The factory's
  `add_cli_args()` method registers any provider-specific CLI flags automatically.

## Contributing

Before requesting a review, make sure the CI pipeline passes on your pull request. Once the pipeline is green, request a review from [@dchernykh1984](https://github.com/dchernykh1984).
