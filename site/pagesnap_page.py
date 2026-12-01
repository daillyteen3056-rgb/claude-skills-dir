"""PageSnap page (/tools/pagesnap/), used by build.py."""
import json

STORE_URL = "https://chromewebstore.google.com/detail/khmlbjlgoiionbapoicbepgmfkdjchji"

BODY = f"""<section class="hero" style="padding:44px 0 20px">
<h1>PageSnap: full-page screenshots for Claude Code</h1>
<p>A Chrome extension that captures an entire web page in one click, lets you mark it up with arrows, boxes, text and blur, then saves it as PNG or PDF. Handy when you want Claude to see the whole page, not just the part that fits on your screen, and new in 1.2: <strong>Copy for AI</strong> splits long pages into parts Claude can actually read.</p>
<p style="margin-top:20px"><a class="btn" href="{STORE_URL}" rel="noopener">Add PageSnap to Chrome &rarr;</a></p>
<p style="opacity:.7;font-size:14px;margin-top:10px">Free: 5 full-page captures per day. Pro: one-time $7 for unlimited captures and PDF. No subscription. Made by the SkillNest team.</p>
</section>
<section class="detail" style="display:block;padding-top:10px">
<h2>Why a full-page screenshot helps with Claude Code</h2>
<p>When you ask Claude Code to fix a layout bug or rebuild a page, a screenshot of the visible area often leaves out the part that matters: the footer that overlaps, the card that breaks at the bottom of the list, the form that wraps on the third row. A full-page capture gives Claude the whole picture in one image, so it can compare the result against what you expect without guessing.</p>
<p>Mark up the capture before you paste it. An arrow pointing at the broken element and a short note ("this should be 2 columns") is clearer than a paragraph of description, and blurring emails or tokens keeps private data out of the chat.</p>

<h2>Copy for AI: long pages Claude can actually read</h2>
<p>Claude, ChatGPT and Gemini shrink large images before the model sees them. A 1280&times;9000 full-page screenshot arrives as a thin, blurry strip, so the model can't read the text you wanted it to look at.</p>
<p>PageSnap's <strong>&#10024; Copy for AI</strong> button splits the capture into parts that stay within those size limits (about 1.15 megapixels and 1,568 pixels on the long edge each), so every word keeps its size. It cuts in the blank space between paragraphs instead of through a line of text, labels each part "Part 2 of 6", and gives you a short note to paste first so the model treats the parts as one page. Copy them one by one (press <code>C</code>) or download them all.</p>

<h2>What PageSnap does</h2>
<h3>Capture</h3>
<p>Full-page screenshots of long pages, stitched automatically, or just the visible area. Sticky headers and chat bubbles are hidden after the first screen so they don't repeat down the image. Keyboard shortcut: <code>Alt+Shift+S</code>.</p>
<h3>Annotate</h3>
<p>Arrows, rectangles, highlights and text labels, plus a blur tool for anything private. Undo is one click away.</p>
<h3>Export</h3>
<p>Copy the image to your clipboard to paste straight into Claude, download it as PNG, or save it as a multi-page PDF.</p>
<h3>Private by design</h3>
<p>Screenshots are processed entirely in your browser. Nothing is uploaded, there is no account, no tracking and no ads.</p>

<h2>Free and Pro</h2>
<p>The free version includes 5 full-page captures a day, visible-area captures, annotations, PNG export and copy to clipboard. PageSnap Pro is a one-time $7 upgrade that removes the daily limit and adds PDF export. There is no subscription.</p>

<h2>How to use it with Claude Code</h2>
<ol>
<li>Open the page you are working on and press <code>Alt+Shift+S</code> (or click the PageSnap icon and choose <em>Full page</em>).</li>
<li>In the editor, draw an arrow or box around the problem and add a one-line note.</li>
<li>Click <em>Copy</em> for a short page. For a long one, click <em>&#10024; Copy for AI</em>, paste the note, then paste the parts in order.</li>
</ol>
<p>Working on skills rather than pages? Use the <a href="/tools/skill-md-validator/">SKILL.md Validator</a> to find out why a skill isn't loading.</p>

<h2>FAQ</h2>
<h3>Does PageSnap send my screenshots anywhere?</h3>
<p>No. Capturing, stitching, editing and exporting all happen locally in your browser.</p>
<h3>Which browsers does it work in?</h3>
<p>Chrome and other Chromium browsers that install extensions from the Chrome Web Store, such as Edge and Brave.</p>
<h3>Why can't Claude read the text in my full-page screenshot?</h3>
<p>Because AI chats downscale very tall images until the text is too small to read. Use <em>Copy for AI</em> in PageSnap 1.2 or later: it splits the page into readable parts, sized for Claude, ChatGPT and Gemini.</p>
<h3>Why are some very long pages cut off?</h3>
<p>Browsers limit how large a single image can be, so PageSnap stops at about 30,000 pixels of page height. That covers almost every real page; for endless feeds, scroll to the part you need and capture from there.</p>
<p style="margin-top:24px"><a class="btn" href="{STORE_URL}" rel="noopener">Get PageSnap from the Chrome Web Store &rarr;</a></p>
</section>
"""

JSONLD = [
    {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": "PageSnap",
        "applicationCategory": "BrowserApplication",
        "operatingSystem": "Chrome",
        "url": STORE_URL,
        "description": "Chrome extension for full-page screenshots with annotation, blur, PNG/PDF export and Copy for AI, which splits long pages into parts AI models can read. Runs locally in the browser.",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    },
    {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": "Does PageSnap send my screenshots anywhere?",
             "acceptedAnswer": {"@type": "Answer", "text": "No. Capturing, stitching, editing and exporting all happen locally in your browser."}},
            {"@type": "Question", "name": "Is PageSnap free?",
             "acceptedAnswer": {"@type": "Answer", "text": "Yes. The free version includes 5 full-page captures a day. PageSnap Pro is a one-time $7 upgrade for unlimited captures and PDF export."}},
            {"@type": "Question", "name": "How do I take a full-page screenshot for Claude?",
             "acceptedAnswer": {"@type": "Answer", "text": "Press Alt+Shift+S with PageSnap installed, mark up the capture, click Copy and paste the image into Claude Code or claude.ai."}},
            {"@type": "Question", "name": "Why can't Claude read the text in my full-page screenshot?",
             "acceptedAnswer": {"@type": "Answer", "text": "AI chats downscale very tall images until the text is unreadable. PageSnap's Copy for AI splits long pages into labeled parts sized for Claude, ChatGPT and Gemini so the text stays readable."}},
        ],
    },
]


def render_pagesnap(layout) -> str:
    extra = "".join('<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace("</", "<\\/") + "</script>" for j in JSONLD)
    return layout(
        title="PageSnap: Full-Page Screenshots for Claude Code | SkillNest",
        description="Chrome extension to capture a full web page, annotate it with arrows, boxes and blur, and paste it into Claude Code. Free daily captures, one-time $7 Pro. Nothing uploaded.",
        body='<div class="wrap">' + BODY + '</div>',
        canonical="/tools/pagesnap/",
        extra_head=extra,
    )
