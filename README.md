# Harry100KR Notes

A blog about test automation, delivery pipelines and AI agents. Every post links the evidence behind it.

## Run it locally

You need Node.js 24 and pnpm 11.

```bash
pnpm install
pnpm run dev      # http://localhost:4321
pnpm run build    # type check, build, search index
pnpm run preview  # serve the build, search included
```

Posts are Markdown or MDX files in `src/content/posts/`. A post with `draft: true` is left out of the build.

`examples/` holds the code and data behind posts. Each folder has its own README and tests.

A push to `main` runs `.github/workflows/site.yml`, which tests the examples, checks and builds the site, and deploys it to GitHub Pages.

## Credits

The theme is adapted from [AstroPaper](https://github.com/satnaing/astro-paper) by Sat Naing (MIT, see [LICENSE](LICENSE)). The typefaces are [Mona Sans](https://github.com/github/mona-sans) and [Google Sans Code](https://github.com/googlefonts/googlesans-code) (both SIL OFL 1.1).
