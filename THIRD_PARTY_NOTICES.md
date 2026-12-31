# Third-party notices

The MIT License in `LICENSE` covers THE TEAM's own files. The three libraries below are bundled with THE TEAM and stay under their own licenses. Their complete license texts are in the `licenses` folder. Anyone who redistributes THE TEAM must follow those licenses as well.

| Library | File in THE TEAM | What it does | License | License text | Source |
| --- | --- | --- | --- | --- | --- |
| marked 12.0.2 | `static/marked.min.js` | Turns Markdown into formatted text | MIT. The file also carries John Gruber's original Markdown license (BSD-style) | `licenses/marked-LICENSE.md` | github.com/markedjs/marked |
| DOMPurify 3.5.2 | `static/purify.min.js` | Cleans the formatted AI answers to reduce the risk of malicious code running in the console | Apache 2.0 or MPL 2.0; THE TEAM uses it under Apache 2.0 | `licenses/DOMPurify-LICENSE.txt` | github.com/cure53/DOMPurify |
| pypdf 7.4.2 | `vendor/pypdf-7.4.2-py3-none-any.whl` | Reads the text out of PDF attachments | BSD 3-Clause | `licenses/pypdf-LICENSE.txt` | pypi.org/project/pypdf |

marked and pypdf are bundled exactly as published. DOMPurify is the published `dist/purify.min.js` with one change: the source-map reference line at the end was removed. Its copyright header is kept.

The DOMPurify bundled here had no known advisories when THE TEAM 0.9 was released (`npm audit`, December 30, 2026). Version 3.1.6, which this release replaced, was affected by several advisories.

SHA-256 checksums of the bundled files:

```
15fabce5b65898b32b03f5ed25e9f891a729ad4c0d6d877110a7744aa847a894  static/marked.min.js
6b13bcb34954fac7b2af5ffbe412185c55df54e651eaab2d47a5f9e79e5fa42a  static/purify.min.js
50c057d2928b337757944aff50d9da4f72666381f9f94f3684f490f1380bd3f7  vendor/pypdf-7.4.2-py3-none-any.whl
```
