"""Hand-written intros and example prompts for the /best/<topic>/ guide pages (used by build.py)."""

BEST_GUIDES = {
    "seo": (
        "SEO skills turn Claude Code into an on-page and technical SEO assistant that works directly on your files. "
        "Instead of pasting pages into a chat, you point Claude at a build folder or a list of URLs and the skill supplies "
        "the checklist: titles and meta descriptions, canonical tags, structured data, internal links, sitemaps and robots rules. "
        "The best ones return a prioritized list of fixes and can edit your templates for you. They work best on static sites "
        "and frameworks where the HTML lives in your repo. Treat their output as an audit, not a promise of rankings: rankings "
        "still depend on content quality, links and time. Check which files a skill may change before running it on a production repo.",
        ["Run a technical SEO audit on my build folder and list fixes by priority",
         "Write a title and meta description for every page in /blog"],
    ),
    "marketing": (
        "Marketing skills package repeatable marketing work, such as landing-page copy, conversion reviews, email sequences, "
        "ad variations and launch checklists, into instructions Claude Code loads when you ask for that task. Because they run "
        "inside your project, they can read your real product pages, README or docs instead of a summary you paste in, which "
        "makes the output more specific. Most are pure prompt skills: no API keys and nothing to configure beyond copying the "
        "folder. Use them for first drafts and structured reviews, then edit for your own voice. Generated copy still needs a "
        "human pass for claims, pricing and legal wording. If a skill bundles many sub-skills, install it once and call each task by name.",
        ["Review my landing page for conversion problems and suggest a stronger headline",
         "Draft a 3-email launch sequence for this product"],
    ),
    "writing": (
        "Writing skills give Claude Code a house style: how to structure a blog post, tighten a draft, write release notes or "
        "documentation, or remove the tell-tale patterns of AI-generated text. A good writing skill states its rules concretely, "
        "such as sentence length, banned phrases and heading structure, so results stay consistent across sessions instead of "
        "depending on how you phrase each request. They are especially useful in docs repos and content sites where the Markdown "
        "lives next to the code. Combine one structural skill (outlines, docs format) with one editing skill (clarity, humanizing) "
        "rather than stacking several with conflicting rules. As with any generated text, fact-check names, numbers and quotes before publishing.",
        ["Edit this draft for clarity and cut it by 20 percent",
         "Rewrite these release notes so they read naturally, not like AI"],
    ),
    "video": (
        "Video skills cover the parts of video work that can be expressed as code or text: scripts and storyboards, cutting long "
        "recordings into short clips, subtitles, and programmatic videos built with tools such as Remotion or FFmpeg. Claude Code "
        "runs these steps in your terminal, so a skill can chain commands (transcribe, pick highlights, render) that would otherwise "
        "be manual. Many video skills depend on local tools like FFmpeg, Node or Python packages, or on third-party APIs, so read "
        "each README for prerequisites before installing. Rendering is CPU-heavy; test on a short clip first. For anything you "
        "publish, review captions and cuts by hand, because automatic transcription and highlight detection still make mistakes.",
        ["Cut this recording into three 60-second clips with subtitles",
         "Write a script and shot list for a 90-second product demo"],
    ),
    "design": (
        "UI design skills give Claude Code design judgment it lacks by default: spacing and type scales, color contrast, component "
        "patterns, and ways to avoid the generic look of AI-generated interfaces. They are most useful when Claude writes frontend "
        "code in React, Vue, Tailwind or plain HTML and CSS, because the skill's rules apply directly to the components it produces. "
        "Some focus on visual taste and art direction, others on accessibility or on matching an existing design system. Pick one "
        "primary design skill so rules don't conflict, and give it a reference such as a screenshot, a brand color or an existing "
        "page. Always check the result in a browser at several screen sizes before shipping it.",
        ["Redesign this pricing page so it looks less generic, keeping our brand colors",
         "Audit these components for spacing, contrast and accessibility issues"],
    ),
    "python": (
        "Python skills encode the conventions an experienced Python developer applies: project layout, type hints, docstrings, "
        "pytest structure, packaging and dependency management. With a skill installed, asking Claude Code to add tests or refactor "
        "a module into a package follows the same steps every time instead of varying with your wording. The most useful ones read "
        "your existing configuration, such as pyproject.toml, conftest.py and linter settings, and follow it rather than imposing "
        "their own. Check whether a skill assumes a tool you don't use, such as uv, Poetry, ruff or black. Testing and code-review "
        "skills make a good first install, because their output is easy to verify by running your test suite.",
        ["Write pytest tests for utils.py covering edge cases and errors",
         "Add type hints and Google-style docstrings to this module"],
    ),
    "react": (
        "React and Next.js skills give Claude Code framework-specific rules: component structure, hooks, server versus client "
        "components, data fetching, routing and performance patterns. They matter because React advice changes quickly between "
        "versions, and a skill can pin the conventions your project actually uses. Prefer skills that state the versions they target "
        "and that read your setup (package.json, App Router or Pages Router, your styling approach) instead of rewriting it. Pair one "
        "framework skill with a design or testing skill rather than installing several overlapping React skills. After generating "
        "components, run your type checker, linter and tests, and check the page in a browser: generated UI can compile and still behave wrongly.",
        ["Convert this page to a server component and move data fetching to the server",
         "Find unnecessary re-renders in this component tree and fix them"],
    ),
    "testing": (
        "Testing skills make Claude Code write tests the way a careful engineer would: cover the happy path, edge cases and error "
        "cases, isolate side effects with fixtures and mocks, then run the suite to confirm everything passes. Without a skill, "
        "generated tests often assert trivial things or copy the implementation into the expected values. Good testing skills tell "
        "Claude to read your existing test setup first and follow its conventions, and to report real bugs instead of weakening a "
        "test until it passes. There are skills for unit tests (pytest, Jest, Vitest), browser end-to-end tests (Playwright) and "
        "test-driven workflows. Their output is easy to verify: run the tests and read a few assertions before you merge.",
        ["Write unit tests for the payment module and run them",
         "Add a Playwright test for the signup flow"],
    ),
    "git": (
        "Git and GitHub skills standardize the small, frequent version-control tasks: commit messages written from the staged diff, "
        "pull request descriptions, change reviews, branch management and release notes. Because Claude Code can run git commands "
        "itself, a skill can read the real diff and history instead of relying on your description. Look for skills that follow a "
        "convention you already use, such as Conventional Commits, and that say what they will run before running it. Be careful "
        "with skills that rewrite history, force-push or delete branches; keep those manual or require confirmation. A commit-message "
        "or PR-description skill is a low-risk first install with an immediate payoff.",
        ["Write a Conventional Commit message for my staged changes",
         "Draft a pull request description for this branch with a test plan"],
    ),
    "docker": (
        "Docker and DevOps skills help Claude Code write and review Dockerfiles, Compose files, CI pipelines and deployment configs. "
        "Typical wins are smaller images from multi-stage builds, better layer caching, running as a non-root user, pinned base images "
        "and health checks. Because these files affect production, prefer skills that explain each change and keep behavior the same "
        "unless you ask otherwise. Skills that deploy or change cloud resources should ask for confirmation and should not get "
        "production credentials by default. Check which tools a skill assumes (GitHub Actions, Kubernetes, Terraform) and validate every "
        "change by building the image and running the pipeline on a branch before merging.",
        ["Optimize this Dockerfile for size and caching without changing behavior",
         "Write a GitHub Actions workflow that runs tests on every pull request"],
    ),
    "security": (
        "Security skills turn Claude Code into a reviewer that looks for injection flaws, hard-coded secrets, vulnerable dependencies, "
        "weak authentication and risky shell commands. Some audit your code; others guard Claude itself, for example by blocking "
        "destructive commands or by scanning other skills for malicious instructions before you install them. That second group matters "
        "because a skill is instructions plus optional scripts, and a malicious one can tell the agent to run anything. Consider "
        "installing a guard or scanner before trying many third-party skills. Treat audit findings as leads to verify, not proof: automated "
        "reviews produce false positives and miss logic flaws. Only run penetration-testing skills against systems you own or are authorized to test.",
        ["Review this API for injection, auth and secrets issues",
         "Scan the skills in ~/.claude/skills for risky instructions"],
    ),
    "data": (
        "Data analysis skills guide Claude Code through the whole loop of working with data: loading CSV, Excel or database tables, "
        "cleaning them, writing SQL or pandas code, and producing charts or dashboards. Because the work happens in your project, "
        "Claude runs the code and checks the numbers instead of estimating them in prose. Good data skills insist on inspecting the "
        "data first (columns, types, missing values) and on showing the query or code behind every figure. Some specialize in "
        "visualization style, others in a particular warehouse or BI tool. Keep sensitive data local, check which libraries a skill "
        "expects, and spot-check results against a source you trust before sharing them.",
        ["Clean sales.csv, then chart monthly revenue by region",
         "Write a SQL query for 30-day retention and explain the result"],
    ),
    "research": (
        "Research skills structure how Claude Code gathers and synthesizes information: searching several sources, reading papers "
        "or long documents, tracking citations and writing a report with the evidence attached. Some focus on academic work such as "
        "literature reviews, paper summaries and a draft, review and revise cycle. Others scan recent discussion on sites like Reddit, "
        "Hacker News or X to see what people are saying about a topic. Many need web access or API keys for specific sources, so check "
        "the README before installing. The value of a research skill is consistency: the same method, the same output structure and "
        "sources you can check. Open the cited sources yourself before relying on a conclusion.",
        ["Research what developers said about this library in the last 30 days",
         "Summarize these five papers and compare their methods"],
    ),
    "documents": (
        "Document skills let Claude Code create and edit real files instead of describing them: Word documents, PDFs, PowerPoint "
        "decks, spreadsheets and Markdown. Anthropic's own skills repository includes skills for docx, pdf, pptx and xlsx, and the "
        "community has added converters, form fillers, report generators and slide builders. These skills usually rely on Python or "
        "Node libraries for each format, so check the prerequisites in each README. They shine at repeatable paperwork: turning data "
        "into a formatted report, filling a template, or pulling tables out of PDFs. Open the generated file before sending it, because "
        "layout, fonts and page breaks are the parts most likely to need a manual fix.",
        ["Turn report.md into a formatted Word document with a table of contents",
         "Extract the tables from invoice.pdf into a spreadsheet"],
    ),
    "obsidian": (
        "Obsidian and note-taking skills help Claude Code work with a Markdown knowledge base: creating notes with consistent "
        "frontmatter, linking related notes, building indexes and maps of content, and summarizing or reorganizing folders. Because an "
        "Obsidian vault is simply a folder of Markdown files, Claude Code can work on it directly when you open the vault as a project. "
        "Look for skills that respect your existing conventions (tags, link style, folder structure, templates) instead of imposing new "
        "ones. Back up or commit the vault before running a skill that renames or moves many files. Note skills pair well with research "
        "and writing skills for capturing sources and turning notes into drafts.",
        ["Create a map-of-content note linking everything tagged #project",
         "Find orphan notes in my vault and suggest where to link them"],
    ),
    "automation": (
        "Automation skills let Claude Code drive tools beyond your codebase: controlling a browser, scraping or crawling websites, "
        "filling forms, calling APIs and chaining steps into repeatable workflows. The skill supplies the procedure (which pages to "
        "visit, what to extract, how to handle errors), so a task you run every week behaves the same each time. Many depend on browser "
        "automation tools such as Playwright or on external services, so check prerequisites and any API costs. Respect websites' terms "
        "of service and rate limits when scraping. For workflows that submit forms, send messages or spend money, keep a confirmation "
        "step in the skill instead of letting it run unattended from start to finish.",
        ["Scrape the changelog pages of these three tools into one Markdown file",
         "Build a script that checks our pricing page every day and reports changes"],
    ),
    "mcp": (
        "Skills and MCP servers solve different problems, and many projects in this list combine them. An MCP server gives Claude Code "
        "new tools, such as access to a database, an API or an app, while a skill gives it instructions for doing a task well. The "
        "skills here help you build MCP servers, wire them into your workflow or use specific MCP tools effectively. MCP servers are "
        "added with <code>claude mcp add</code> or a shared <code>.mcp.json</code> file in your project; skills are folders copied into "
        "<code>~/.claude/skills/</code> or <code>.claude/skills/</code>. Before connecting a server, check what data it can read and "
        "write and which credentials it needs. Not sure which you need? Read "
        "<a href=\"/blog/claude-code-skills-vs-mcp-servers/\">Claude Code skills vs MCP servers</a>.",
        ["Scaffold an MCP server in TypeScript that exposes our REST API",
         "Explain which MCP tools are connected and what each one can access"],
    ),
    "game-dev": (
        "Game development skills help Claude Code work with game engines and asset pipelines: scaffolding projects in engines such as "
        "Godot or Unity, writing gameplay scripts, generating sprites and effects, and organizing an agent workflow for a small game "
        "team. Game projects mix code with large binary assets, so check whether a skill expects a particular engine version or asset "
        "tool before installing it. Agent-team skills split the work across roles such as designer, programmer and QA, which helps on "
        "larger prototypes but adds overhead to small ones. As with any generated code, run the game and play through the parts that "
        "changed: engines often accept scripts that still misbehave at runtime.",
        ["Scaffold a 2D platformer in Godot with a player controller",
         "Add a pause menu and save system to this game"],
    ),

    # --- New discovery pages (added for SEO: high-intent "best X" queries) ---
    "typescript": (
        "TypeScript skills help Claude Code write and maintain type-safe code without you fighting the compiler. "
        "The best ones understand your existing tsconfig, respect strict null checks, infer types from usage rather than annotating everywhere, "
        "and can refactor from any to concrete shapes across many files at once. They flag unsafe casts and suggest discriminated unions "
        "where you had loose booleans. They work best on repos that already have TypeScript configured; converting a JavaScript project is a separate job.",
        ["Convert this file from JavaScript to strict TypeScript without changing runtime behavior",
         "Find every `any` in src/ and propose a concrete type based on how the value is used"],
    ),
    "rust": (
        "Rust skills help Claude Code work with the borrow checker rather than against it. "
        "Good ones handle lifetime annotations, Result and Option propagation, and common async patterns with tokio. "
        "They can take a working prototype and make it idiomatic — replacing unwraps with proper error types, pushing iterators where you had loops, "
        "and suggesting zero-copy alternatives. They assume cargo is available locally and that you have compiled at least once.",
        ["Replace every unwrap() in this crate with a proper Result-returning error type",
         "Make this function generic over any iterator of T instead of taking Vec<T>"],
    ),
    "golang": (
        "Go skills help Claude Code produce idiomatic Go: small interfaces, context propagation, explicit error returns, table-driven tests. "
        "They understand that in Go, verbose and obvious beats clever and generic. "
        "The best ones can bootstrap a well-structured service with handlers, middleware, graceful shutdown, and the Makefile targets you would actually run.",
        ["Set up a Go HTTP service with graceful shutdown, structured logging and a /healthz endpoint",
         "Add table-driven tests for every exported function in this package"],
    ),
    "debugging": (
        "Debugging skills turn Claude Code into a methodical bug-hunter rather than a guess-and-check assistant. "
        "The best ones ask for the actual error output and reproduction steps before proposing fixes, bisect through recent commits when the bug is new, "
        "and distinguish between the symptom and the root cause. They add diagnostic logging, reproduce the failure in a test, then write the fix — in that order.",
        ["Help me find the root cause of this intermittent test failure, not just a workaround",
         "Add diagnostic logging around the bug, reproduce it, then write a regression test"],
    ),
    "refactoring": (
        "Refactoring skills let Claude Code change the shape of your codebase without changing its behavior. "
        "The best ones work in small verifiable steps: extract a function, run the tests, commit, repeat. "
        "They can rename across files without breaking imports, pull duplicate logic into a shared module, and migrate from one framework version to the next with a rollback plan. "
        "Always run tests before and after — even a careful refactor can break a subtle contract.",
        ["Extract the duplicated validation logic in these 3 handlers into a shared middleware",
         "Migrate this file from the v1 API to v2, keeping the external interface unchanged"],
    ),
    "api": (
        "API skills help Claude Code design, implement, and document HTTP and GraphQL endpoints. "
        "The best ones start from the contract — an OpenAPI spec or GraphQL schema — then generate server and client code consistent with it. "
        "They handle the unglamorous parts correctly: pagination, idempotency keys, rate limits, proper status codes, and useful error bodies. "
        "They can also diff two versions of your schema and tell you what breaks downstream consumers.",
        ["Design a REST API for this feature with proper status codes, error shapes and pagination",
         "Generate an OpenAPI spec from the handlers in this folder and flag inconsistencies"],
    ),
    "database": (
        "Database skills help Claude Code work with schemas, queries, and migrations as first-class artifacts instead of afterthoughts. "
        "The best ones understand that a bad index is worse than no index, that migrations must be reversible, and that an ORM can hide an N+1 query for a long time. "
        "They can read EXPLAIN output, propose composite indexes for your actual query patterns, and write migration scripts that run safely on production-scale tables.",
        ["Find the N+1 queries in this code and rewrite them with a single join or a batched load",
         "Write a reversible migration that adds a composite index on (user_id, created_at DESC)"],
    ),
    "beginners": (
        "Skills for beginners lower the activation energy of Claude Code: they explain what they are doing, ask fewer surprising questions, and default to safe operations on your repo. "
        "The best ones include setup checklists, a working example you can run in two minutes, and clear stopping conditions when something looks off. "
        "They are a good choice for your first week and remain useful later when you onboard someone new.",
        ["Walk me through setting this up step by step and explain what each file does",
         "Make the safest possible change to this file, and tell me what you are about to do first"],
    ),
    "mobile": (
        "Mobile skills help Claude Code work on iOS, Android and cross-platform projects — Swift, Kotlin, React Native, Flutter. "
        "The best ones understand the platform conventions rather than porting web patterns directly: safe area insets, dark mode, dynamic type, reduced motion, "
        "and the specific quirks of each store review process. They can also run and debug on a simulator when you have one connected locally.",
        ["Add dynamic type and dark mode support to this screen, keeping the existing layout",
         "Convert this React Native component to a native SwiftUI equivalent"],
    ),
    "ai-ml": (
        "AI and ML skills help Claude Code work with LLMs, embeddings, vector stores and small models — the layer that sits between your product and the model provider. "
        "The best ones treat prompts as versioned artifacts, cache responses when it is safe to, and fall back gracefully when a model is slow or down. "
        "They can also evaluate a prompt change on a small dataset before you ship it, instead of relying on vibes.",
        ["Add a cache layer in front of my LLM calls with a safe key based on the prompt and model",
         "Set up an eval harness for this prompt and run my two candidate versions on 50 saved examples"],
    ),
    "humanizer": (
        "Humanizer skills rewrite AI-generated text so it reads like a person wrote it: they cut the stock phrases, "
        "vary sentence length, drop the reflexive lists of three and the hedging that marks machine prose. "
        "Several are language-specific (Chinese, Russian, German, Indonesian), and some target a register such as academic writing. "
        "Use them to edit your own drafts into your voice, not to pass detection on work you are required to write yourself. "
        "Always reread the result: a humanizer can change meaning when it rephrases technical or factual claims.",
        ["Rewrite this blog post so it sounds like me: shorter sentences, no filler, keep every fact",
         "Edit this abstract to remove AI-sounding phrasing without changing any of the claims"],
    ),
    "web-design": (
        "Web design skills push Claude Code past the generic look of AI-built sites: the same centred hero, purple gradient and "
        "four cards in a grid. They give Claude concrete rules for layout, typography, spacing, colour and motion, and some add "
        "a review step that critiques a page before you ship it. Use them when you build or redesign a marketing site, landing "
        "page or portfolio in your own repo, where Claude can edit the HTML, CSS or components directly. Pair one design skill "
        "with your framework's own conventions rather than stacking several with clashing rules, and check the result on a real "
        "phone: most visitors will see it there first.",
        ["Redesign this landing page so it doesn't look AI-generated, keep the copy",
         "Review my homepage on mobile and list the layout problems by priority"],
    ),
    "presentations": (
        "Presentation skills turn Claude Code into a deck builder: they produce PowerPoint (.pptx) files, HTML slide decks or "
        "diagrams from an outline, a document or a codebase, following a layout and style you can reuse. The better ones control "
        "slide structure, fonts and spacing instead of leaving it to chance, and some convert HTML slides into editable PowerPoint "
        "so you can finish them by hand. Most need Python or Node packages to write .pptx files, so check the README before "
        "installing. Generated decks are a strong first draft; review every number, chart and claim before you present it.",
        ["Turn this README into a 10-slide pitch deck as a .pptx file",
         "Make an HTML slide deck from my notes with one idea per slide"],
    ),
    "image-generation": (
        "Image generation skills connect Claude Code to image models such as Gemini's Nano Banana or GPT Image, so you can "
        "generate and edit images from the terminal, in batches, with the prompt and settings saved next to your project. Good "
        "ones help write the prompt, keep a consistent style across a set, and resize or convert the output for the web. Nearly "
        "all of them call a paid API, so you need an API key and should check the per-image cost; some estimate it before each "
        "call. Review generated images for errors in text, hands and logos, and check the model's terms before commercial use.",
        ["Generate a 1200x630 blog header image in our brand colours, as WebP",
         "Create five icon variations in the same flat style"],
    ),
    "finance": (
        "Finance skills help Claude Code with financial analysis: reading statements, building models, tracking a portfolio, "
        "researching stocks or crypto, and working through tax or budgeting questions with your own data. They are most useful "
        "for structured, repeatable work such as pulling figures from filings into a spreadsheet or running the same screen every "
        "week. Several connect to market-data APIs that need keys. Treat their output as analysis to check, not advice: verify "
        "numbers against the source, and never let an agent place trades or move money without your explicit confirmation.",
        ["Pull revenue and margins from these 10-K filings into a table",
         "Summarise my portfolio's sector exposure from this CSV"],
    ),
    "resume": (
        "Resume and job search skills help with the parts of a job hunt that repeat for every application: tailoring a resume or "
        "CV to a job description, writing cover letters, tracking applications, preparing for interviews and evaluating offers. "
        "Because they run on your own files, they can rework your real resume instead of a pasted summary and keep every version "
        "in one folder. On the hiring side, some skills write job descriptions or structure interview panels. Always reread "
        "anything you send: check dates, titles and numbers, and make sure the result still sounds like you.",
        ["Tailor my resume to this job description and list the changes you made",
         "Write a short cover letter for this role using my resume"],
    ),
    "students": (
        "Study skills use Claude Code as a tutor and study assistant: turning notes or a textbook chapter into study guides and "
        "flashcards, explaining a codebase or paper step by step, building cheat sheets, or preparing a thesis defence deck. "
        "They work best on material you already have, such as lecture notes, PDFs or a course repo, so the output follows your "
        "syllabus rather than a generic summary. Use them to understand and practise, not to hand in generated work: check your "
        "school's rules on AI use, and verify facts and citations against the original sources.",
        ["Make a study guide and 20 flashcards from these lecture notes",
         "Explain this codebase to me as if I were new to the language"],
    ),
    "token-usage": (
        "Token-saving skills reduce how much context Claude Code uses, so sessions last longer before hitting usage limits and "
        "cost less on the API. They work in different ways: keeping large tool output out of the context window, moving plans "
        "and notes into files instead of the conversation, trimming verbose answers, or finding what is eating your tokens. "
        "The biggest wins usually come from fewer, smaller skills and MCP servers loaded at start-up, since each one adds to every "
        "session. Measure before and after with /context or your usage page, because savings vary a lot by workflow.",
        ["Find what is using the most context in this session",
         "Keep large command output out of the conversation and summarise it instead"],
    ),
}
