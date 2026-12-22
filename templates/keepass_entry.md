# KeePass entry setup

Create one entry in your `.kdbx` database per training service.
The tool matches entries by **Title** and **URL**, so these two fields are critical.

## Required fields

| KeePass field | Value for Garmin Connect | Value for intervals.icu | Value for a cycling-site site |
|---|---|---|---|
| Title | `garmin` | `intervals` | `cycling-site` |
| URL | `https://connect.garmin.com` (any value containing this substring) | `https://intervals.icu` | the site's address, e.g. `https://universalbicycle.team` |
| Username | your Garmin Connect e-mail | any label, e.g. your e-mail | any label, e.g. your e-mail |
| Password | your Garmin Connect password | your API key (intervals.icu Settings -> Developer Settings) | your personal API token (the site's profile -> API access) |

The **Title** must match the connector name passed to `--connector`.
The **URL** is matched as a substring, so `https://connect.garmin.com` and
`connect.garmin.com` both work. For a cycling-site site the URL is also where the
token goes: its host must be the host of `--site-url`.

## Usage

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector garmin \
  --credentials-provider keepass \
  --creds-keepass /path/to/database.kdbx
```

The master password is read from:
1. `--keepass-password PASSWORD` CLI flag
2. `KEEPASS_PASSWORD` environment variable
3. Interactive prompt (if neither of the above is set)

## Multiple accounts

If you have more than one Garmin entry in the database, use `--login` to pick the right one:

```bash
uv run training-plan-generator upload \
  --plan templates/workout_garmin.json \
  --connector garmin \
  --credentials-provider keepass \
  --creds-keepass /path/to/database.kdbx \
  --login your@email.com
```
