# Posts2Blog

Posts2Blog is a set of Python tools to convert social media posts into Hugo blog posts and organize them using AI.

## Workflow

1. **Convert** a Twitter archive into Hugo posts with `tweets_to_hugo.py`. Each thread becomes one post.
2. **Categorize** the posts with AI using `curate_posts.py` and a `categorize` prompt. Posts are moved into one folder per category.
3. **Fix** the categories by hand: review the AI results and apply corrections from a CSV file with `fix_categories.py`.
4. **Label** the posts of a category with AI using `curate_posts.py` and a `label` prompt. Posts get a title, summary, slug and tags.

## Installation

Requires Python 3.12 and [Poetry](https://python-poetry.org/):

```bash
$ poetry install
```

AI engines use the credentials already configured on the machine:

- **Google Vertex AI**: Application Default Credentials (`gcloud auth application-default login`).
- **AWS Bedrock**: AWS credentials with access to the model in the configured region.

## Scripts

### `tweets_to_hugo.py`: convert tweets into Hugo posts

Reads `data/tweets.js` from an unzipped Twitter archive and writes one post per thread. Retweets and mentions outside a thread are skipped, and replies are joined to the thread's first tweet.

```bash
$ poetry run python tweets_to_hugo.py archive/ posts/ --after 2020-01-01 --author "Your Name" --timezone "America/Mexico_City" \
    --unsafe --csv threads.csv --username yourusername --tag twitter --origin "Original Tweet"
```

| Option | Description |
| --- | --- |
| `--after`, `--before` | Include only tweets created after or before a date. |
| `--timezone` | Local timezone for post dates, e.g. `America/Mexico_City`. Defaults to UTC. |
| `--author` | Author for the post front matter. |
| `--tag` | Tag added to every post. |
| `--unsafe` | Embed videos with an HTML `<video>` tag. Requires `unsafe` enabled in Hugo's markup configuration. |
| `--origin`, `--username` | Append a link to the original tweet using `--origin` as link text. |
| `--csv` | Write a CSV with every thread for review. |

Posts without media are written as `YYYYMMDD-<tweet id>.md`. Posts with media are written as a folder `YYYYMMDD-<tweet id>/` with an `index.md` and the media files copied from the archive. Existing files with the same name are overwritten.

### `curate_posts.py`: categorize or label posts with AI

```bash
$ poetry run python curate_posts.py <posts> <engine> <prompt> [--sample N] [--csv FILE] [--demo] [--apply]
```

The prompt's `type` decides what the script does:

- **`categorize`**: asks the AI for a category, adds it to the post's tags and moves the post into `<posts>/<category>/`. Categories not listed in the prompt are stored as `invalid`, and responses that cannot be parsed as `error`.
- **`label`**: asks the AI for a title, summary, slug and tags, saves them in the front matter and renames the post using the slug, e.g. `20200629-<tweet id>.md` becomes `20200629-quebranto.md`. Posts with an invalid response are left unchanged.

| Option | Description |
| --- | --- |
| `--sample N` | Process only N random posts. |
| `--csv FILE` | Write the AI results to a CSV file for review. |
| `--demo` | Print the prompt sent to the AI and the parsed response for each post. |
| `--apply` | Save the changes. **Without `--apply` no posts are modified.** |

Preview a prompt on a random post before running it on everything:

```bash
$ poetry run python curate_posts.py posts/ engines/bedrock.yaml prompts/categorize.yaml --sample 1 --demo
```

Categorize posts using Google Vertex AI or AWS Bedrock:

```bash
$ poetry run python curate_posts.py posts/ engines/vertexai.yaml prompts/categorize.yaml --csv categories-gemini-pro.csv --apply
$ poetry run python curate_posts.py posts/ engines/bedrock.yaml prompts/categorize.yaml --csv categories-claude-sonnet.csv --apply
```

Label the posts of a category:

```bash
$ poetry run python curate_posts.py posts/cultura/ engines/vertexai.yaml prompts/label-cultura.yaml --csv labels-cultura-gemini-pro.csv --apply
$ poetry run python curate_posts.py posts/cultura/ engines/bedrock.yaml prompts/label-cultura.yaml --csv labels-cultura-claude-sonnet.csv --apply
```

### `fix_categories.py`: apply category fixes from a CSV file

Moves posts between category folders (`<posts>/<category>/`) and marks drafts, based on a CSV file with the columns `id`, `category` and `flags`:

```csv
id,category,flags
20240827-1828467291094466707,tecnología,
20240716-1813234897454043311,cultura,draft
```

The `id` is the post's file or folder name without extension. The flag `draft` sets `draft: true` in the front matter.

```bash
$ poetry run python fix_categories.py posts/ categories-fixes.csv --verbose --apply
```

Use `--verbose` to print every fix. Without `--apply` no posts are modified.

## Configuration

### AI engines (`engines/`)

```yaml
type: bedrock                 # bedrock or vertexai
params:
  region: us-west-2           # vertexai uses `location` instead
  model: <model id>
backoff:                      # Retries when the service throttles requests
  delay: 2                    # Seconds before the first retry
  rate: 2                     # Multiplier for the delay after each retry
  limit: 5                    # Consecutive throttling errors before exiting
```

### Prompts (`prompts/`)

```yaml
type: categorize              # categorize or label
components:                   # Sections of the prompt, sent in this order as <name>...</name>
  objective: ...
  persona: ...
  instructions: ...
params:                       # Generation parameters passed to the engine
  temperature: 0.1
categories: [...]             # categorize: valid categories
tags: [...]                   # label: content types, replaces %TAGS% in the prompt
subjects: [...]               # label: topics, replaces %SUBJECTS% in the prompt
```

The post body is added at the end of the prompt as an `<input>` section. The AI must answer with JSON.

## Project layout

```
tweets_to_hugo.py      Convert a Twitter archive into Hugo posts
curate_posts.py        Categorize or label posts with AI
fix_categories.py      Apply category fixes from a CSV file
modules/post.py        Hugo post: load and save front matter and body
modules/twitter.py     Twitter archive parsing and thread to post conversion
modules/ai.py          Prompts and AI response parsing
modules/engine.py      Base class for AI engines
modules/vertexai.py    Google Vertex AI engine
modules/bedrock.py     AWS Bedrock engine
engines/               AI engine configurations
prompts/               Prompt definitions
```

## TODO

- [ ] Update the models in `engines/`, which date from 2024
