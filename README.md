# prreview

A Claude Code skill that shows what could go wrong in a Bitbucket pull request, and proves it on your computer.

![Review page of an invented shop repo](docs/review.png)

It turns a pull request into one page:

- **Finds** problems with Claude Code's own `/code-review`.
- **Tests** each one with fake data, on the code before the pull request, with it, and with the suggested fix.
- **Ranks** them by how bad and how likely they are. Problems that were there before the pull request are kept apart.
- **Shows** one risk at a time as a short story in 4 steps. The proof, the fix and a comment to copy are one click away.
- **Hands over** to Claude: "Copy prompt to fix" gives Claude Code the problem, a suggested fix and a command that tests its work.

Nothing is posted to Bitbucket. You copy the comment yourself.

## See an example

No pull request and no Claude login needed. The shop repo is invented, but its tests really ran.

```
git clone https://github.com/alfandysurya/prreview
cd prreview
python3 review.py --render docs/example.json
```

## What you need

- Python 3.10 or newer. There is nothing to install: the first review makes its own test environment.
- [Claude Code](https://claude.com/claude-code), logged in, with the Atlassian connector.
- An SSH key for Bitbucket.
- A Mac for the tests. On other systems the page has the risks but no tests.

## Use it

As a web page, where you paste a pull request link:

```
python3 serve.py
```

From the terminal:

```
python3 review.py https://bitbucket.org/team/repo/pull-requests/12
python3 review.py <link> --fix --risk 2     # prompt for Claude to fix one risk
python3 review.py <link> --test --risk 2 --folder <repo>   # test your fix
python3 review.py --list                    # every saved review
```

As a skill in Claude Code, so you can say "review this PR" or "fix risk 2 of PR 12". Run this in the folder you cloned:

```
mkdir -p ~/.claude/skills
ln -s "$PWD" ~/.claude/skills/prreview
```

A review takes about 5 to 15 minutes and uses your Claude plan. If the repo is not on your computer, it asks where to clone it.

## Saved reviews

The same code shows the saved review again. New commits get a new review, and `--refresh` forces one. Each review is kept as
its own version with a date, and `INDEX.md` lists them all.

They are in `~/pr-reviews/reviews`, or in `out/reviews` when this folder has an `out` folder. They hold code from your repos, so
keep them private. Git ignores `out`.

## Limits

- Two reviews of the same code can find different problems. A page without risks does not mean a pull request without bugs.
- "Proven" means the code gives the wrong result for that fake data. It does not mean it happened in production.
- Tests are Python only. SQL for BigQuery runs in DuckDB, so small differences are possible.
- Bitbucket Cloud only.

## Safety

- Tests run in the macOS sandbox: no network, no home folder, no cloud login.
- The web page opens on this computer only. It has no login, so do not put it on a network.
- Your copy of the repo does not change. A fix is made in a separate folder, with one commit per problem that you can undo.

## Tests

```
python3 test_review.py
```

## License

MIT. The fonts Inter and JetBrains Mono have their own license, in `fonts`. The look is based on the Hatch design system.
