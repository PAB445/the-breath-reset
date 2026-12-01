# The Breath Reset

A static website with a concise homepage and dedicated Programme, Breathe with me (`breathe-with-me.html`), Practice and About pages. The Breath Lab lives on Practice; older homepage anchors redirect to their new destinations.

Serve this folder with any static file server, for example `python3 -m http.server 8765`.

Signup forms share `script.js` and `signup-config.js`. Run the signup integration checks with `node --test integrations/google-apps-script/test.cjs`.

`events.html` redirects to `breathe-with-me.html`, preserving query strings and section anchors. The sessions signup retains `events.html` as its integration source for compatibility with the existing Apps Script endpoint.

The Practice page is temporarily hidden from site navigation and the homepage. Its content and direct URL remain available so it can be restored later.

The Essays collection is in `essays.html`. To add a published essay, copy the article structure from `a-year-without-purpose.html`, update its author, writing date, reading time (about 200 words per minute), metadata and sharing image, then add a linked entry to the collection. Keep unpublished manuscripts off the public site.
