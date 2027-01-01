# Instructions for AI agents

This repo has the Beacon documentation site and the files people copy to run a Beacon server. Read
[Contributing](docs/project/contributing.md) first. Its checklist and documentation style apply to you.
This file adds what is easy to get wrong.

## Who the pages are for

| Folder | Reader | Write |
|---|---|---|
| `docs/index.md` | Someone who has just heard of Beacon | What it does, shown with screenshots |
| `docs/user/` | Someone who uses a Beacon site, from complete beginner to experienced | What a page is good for, then how to do it |
| `docs/admin/` | Someone who runs a server, perhaps for the first time | One task per page, in short steps |
| `docs/reference/` | Someone who wants every detail | How it works, all settings, limits, the API |
| `docs/project/` | Contributors | How to contribute and release |

People open documentation because they are new, do not understand something on the screen, have a problem
or want to do a specific thing. Every page should serve one of those.

- Put explanations of how something works inside in the reference, and link to them. Do not let them grow
  back into the user and admin guides.
- Before you add a page, look for one that already covers the subject.
- Keep each fact in one place. If a setting changes, search the whole `docs/` folder for it.

## Writing

- Use plain, short sentences. Explain a technical word the first time, or use an ordinary one.
- Name a feature by its own name in headings: "Live Map", not "Watch your mesh come alive".
- No slogans or sales language. No "not just X but Y", and no lists of three made for
  the rhythm.
- No em dashes.
- Use the names shown in the app, and check them in the app or its source code.
- Do not guess. Check settings, defaults, commands and limits against the files in this repo and the source
  of beacon-server and beacon-web. If you cannot check something, say so to the person you work for.
- Do not add notes about the documentation itself, such as "the network in these screenshots is made up".

## Structure of a page

- Begin with one or two sentences about what the page is for. Do not begin with background.
- Use numbered steps for things done in order, and a block to copy for every command.
- Show settings as a code block titled with the name of the file, not as a table of names and values. Long
  names in tables break on a phone.
- Use tables for short lookups with two columns. Three columns are hard to read on a phone.
- Put special cases and "why" in [questions](#questions) that open on a click.
- Use tabs where the reader has one of several setups, such as **One server** and **Two servers**.
- Use warnings only for things that lose data, lock someone out or expose something.

## Zensical syntax

The site is built with [Zensical](https://zensical.org/docs/authoring/markdown/), which uses Python-Markdown.
It is stricter than Markdown on GitHub. Everything below is turned on in `zensical.toml`. Look there before you
use something that is not in this list, and do not use MkDocs plugins or hooks.

### Rules that differ from GitHub

The strict build finds broken links and missing images. It does not find mistakes like these, so look at the
page in a browser.

- Put a blank line before every list, table, code block and `===`, `!!!` or `///` block. Without it, a list
  becomes part of the paragraph above.
- Indent by **four spaces** for anything inside a list item, tab or admonition. Two or three spaces end the
  list, and the numbers start over.
- HTML blocks need the word `markdown` for the Markdown inside them to work: `<div class="bh-center" markdown>`.
- One `#` heading per page, then `##` and `###`. The heading is the title, so no front matter is needed.

````markdown
1. First step:

    ```bash
    docker compose up -d
    ```

2. Second step.
````

### Links

Link to the `.md` file with a relative path, never to the built address. The id of a heading is its text in
lower case with hyphens. The strict build fails on a link to a page or heading that does not exist.

```markdown
[Alerts](../user/alerts.md)
[Choose a region](first-look.md#choose-a-region)
[Install Beacon](admin/install/one-server.md){ .md-button .md-button--primary }
```

### Code blocks

Always give a language, and a title if the block is part of a file. Use `bash` for commands, `yaml` for
`config.yaml`, `bash` for `.env` and `text` for commands typed on a radio.

````markdown
```yaml title="data/app/config.yaml"
ingest:
  allow_countries: [SE] # (1)!
```

1. The two-letter code of your country.
````

`# (1)!` becomes a marker that opens the note with the same number below the block. It is left out when someone
copies the block. Use it for a note on one line, and plain text for what everyone has to read.

### Tabs

For readers with different setups. Tabs with the same names switch together on the whole site, so write
**One server** and **Two servers** the same way everywhere.

````markdown
=== "One server"

    ```bash
    docker compose up -d app web
    ```

=== "Two servers"

    On the web server:

    ```bash
    docker compose up -d beacon-web
    ```
````

### Questions

```markdown
/// details | Why are no packets arriving?
    type: question
    attrs: {id: no-packets-are-arriving}

The answer. It can have lists, tables and code blocks, and is not indented.

///
```

The two option lines are indented by four spaces and come right after the first line, followed by a blank
line. Leave out the `attrs` line if nothing links to the question. Link to it like a heading:
`troubleshooting.md#no-packets-are-arriving`. It opens by itself. Keep the `id` even if you change the
question.

### Notes and warnings

```markdown
!!! warning "Never enter an admin password"

    The guest password is shared with the observer.

??? warning "Coming from Beacon 1.x?"

    Starts closed. Use it for something only a few readers need.
```

Types in use: `note`, `tip` and `warning`. Always write a title.

### Cards

Only for pages that lead to other pages.

```markdown
<div class="grid cards" markdown>

-   :lucide-server:{ .bh-icon } **Server**

    Receives and stores the packets, and has the API.

    [beacon-server](https://github.com/MeshCore-Beacon/beacon-server)

-   :lucide-globe:{ .bh-icon } **Website**

    The web app you open in a browser.

    [beacon-web](https://github.com/MeshCore-Beacon/beacon-web)

</div>
```

Icons are written `:lucide-name:` or `:fontawesome-brands-name:`. An icon that does not exist is shown as text,
so look at the page.

### Images

```markdown
![The packet analyzer](../assets/screenshots/analyzer.webp){ width="400" height="810" loading="lazy" }
```

A screenshot of a whole window in the user guide has two versions, and the reader sees the one for their
screen:

```markdown
![The packet list](../assets/screenshots/packets.webp){ .bh-wide data-gallery="wide" width="2000" height="1250" loading="lazy" }
![The packet list, on a phone](../assets/screenshots/packets-phone.webp){ .bh-slim data-gallery="phone" width="780" height="1320" loading="lazy" }
```

A click opens the image larger, with the description as its caption. That needs no extra markup.

### Diagrams

Use Mermaid, and `TB` (top to bottom) so the text stays readable on a phone.

````markdown
```mermaid
flowchart TB
    A[Your radio] --> B[Repeater]
    B --> C[Observer]
    C -->|internet| D[Beacon]
```
````

### Small things

```markdown
| Badge | Meaning |
|---|---|
| LIVE | New packets arrive as they are heard. |

**Hop**
:   One repeater passing the packet on.

- [ ] A checkbox the reader can tick

Press ++ctrl+c++ to stop.
```

- Definition lists, the second example, are for `docs/user/words.md`.
- Abbreviations are explained in `docs/includes/abbreviations.md`, one per line: `*[SNR]: Signal-to-noise ratio`.
  They then work on every page, so do not explain them with markup on a page.
- To show a file from the repo, embed it in `docs/reference/server/example-files.md` with
  `--8<-- "config-examples/.env.example"` inside a code block. Do not copy its contents.

### Navigation

A new page is not in the menu until it is in `nav` in `zensical.toml`:

```toml
{ "The tabs" = [
  { "Packets" = "user/packets.md" },
] },
```

When a page moves, is renamed or is removed, a redirect is required. Add the old path, seen from `docs/`:

```toml
[project.plugins.redirects.redirect_maps]
"user/old-name.md" = "user/new-name.md"
```

Delete the old file, otherwise the build fails. Do not leave a file behind that says where the page went. Keep
the redirects that are already there, and point them at the new page if their target moves. The check on pull
requests fails if a page is gone without a redirect.

## Look

- Use what Zensical has before writing CSS: cards, tabs, admonitions, code titles and annotations, icons.
- Colors come from the variables at the top of `docs/stylesheets/extra.css`. Blue is the only accent. The
  Ko-fi button in the footer is the one exception.
- Everything that can be clicked must be easy to see in light mode as well as dark. Light mode is where
  things have disappeared before.
- Cards on the home page have a `lucide` icon with the class `bh-icon`, a bold name, one line of text and one
  link. Keep the number of cards even with the rows.
- The feature slideshow on the home page replaced a long page. Add to it instead of adding sections below.
- The license and the Ko-fi button belong in the footer.
- Redirects and instant navigation stay on. Link previews stay off: they cover the page. Do not add
  `navigation.instant.preview` or the preview extension.
- No decoration without a purpose, such as extra dividers, outlines or animations.

## Screenshots

- Take them only from the demo in `demo/`, as described in
  [Taking screenshots](docs/project/screenshots.md), never from a live server. Real servers show people's names,
  messages and positions. Names and data in examples must be invented too.
- Text in a screenshot has to be readable at the size it is shown. Show the part that matters instead of a
  whole wide window.
- In the user guide, show a browser version with the class `bh-wide` and a phone version with `bh-slim`.
  The markup is under [Images](#images). Add the shot to `demo/screenshots.py`.
- Give every image a width, a height and a text that describes it.

## Do not break

- Documentation belongs in `docs/`. Do not add READMEs in other folders. The ones in the root are there because
  GitHub shows them.
- `docs/mobile/privacy.md` and `docs/mobile/support.md` are linked from the app stores. Do not move or rename
  them, not even with a redirect.
- Every other page can move, but only with a redirect from its old path in `redirect_maps` in `zensical.toml`.
  Update `nav` too, and search for links to the page.
- `site_url` in `zensical.toml` is the address of the site, `https://mcbeacon.net/`. Instant navigation needs it
  to be right.
- The deployment folders and `config-examples/` are used on real servers. Do not change what they do as part of a
  documentation change.
- Never move or rename `docker-deployment-type1/` or `docker-deployment-type2/`. People run Beacon inside them,
  with the database in a folder that git does not track. After a move, `git pull` would leave it behind and
  Beacon would start empty.
- Files that people copy from belong in `config-examples/`.

## Before you say it is done

1. Run `uv run zensical build --clean --strict`. It must report no issues.
2. Run `uv run zensical serve` and look at every page you changed at `http://localhost:8000/`.
   Take screenshots about 1440, 820 and 390 pixels wide, in light and dark mode, and look at them. Playwright
   is in the `demo` dependency group.
3. Check that no page scrolls sideways on a phone, and that links to questions open them.
4. Read the text once more as someone who has never heard of Beacon.
5. Say what you checked and what you did not.

Commit messages follow [Commit messages](docs/project/contributing.md#commit-messages). Pull requests go to
`dev`, and a person has to review and understand the change before it is sent.
