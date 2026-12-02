"""Install guides: one hub plus one page per tool. Appended to BLOG_POSTS by build.py.

Facts checked against the official docs on 2026-12-02:
Claude Code (code.claude.com/docs/en/skills, /plugin-marketplaces), claude.ai help center
(support.claude.com 12512180, claude.com/docs/skills/how-to), VS Code agent skills reference,
GitHub Copilot docs, Codex build-skills docs, Gemini CLI skills docs.
Each post can carry `faq` (rendered + FAQPage schema), `updated` and `cluster`.
"""

UPDATED = "2026-12-02"

INSTALL_POSTS = [
    {
        "slug": "how-to-install-claude-skills",
        "title": "How to install Claude skills: GitHub, marketplace, ZIP or CLI",
        "seo_title": "How to Install Claude Skills: GitHub, Marketplace, ZIP, CLI",
        "description": "Every way to install a Claude skill, with copy-paste commands: from GitHub, a plugin marketplace, the skills CLI or a ZIP upload. Global vs project.",
        "date": UPDATED,
        "cluster": "install",
        "html": """
<p>A Claude skill is a folder with a <code>SKILL.md</code> file inside, plus any scripts or reference files it needs. Installing one means putting that folder where your Claude app looks for skills. Where that is depends on which Claude you use, so start there.</p>

<h2>Step 1: which Claude are you installing for?</h2>
<table>
<thead><tr><th>You use</th><th>How skills get there</th><th>Guide</th></tr></thead>
<tbody>
<tr><td>Claude Code (terminal or the VS Code extension)</td><td>A folder in <code>~/.claude/skills/</code> or the project's <code>.claude/skills/</code></td><td>This page, below</td></tr>
<tr><td>claude.ai in the browser or the Claude desktop app</td><td>Upload a ZIP in <strong>Customize &gt; Skills</strong></td><td><a href="/blog/install-skills-claude-ai-desktop/">claude.ai and Desktop</a></td></tr>
<tr><td>GitHub Copilot in VS Code</td><td>A folder in <code>.github/skills/</code>, <code>.claude/skills/</code> or <code>~/.copilot/skills/</code></td><td><a href="/blog/install-claude-skills-vscode/">VS Code</a></td></tr>
<tr><td>Codex</td><td>A folder in <code>~/.agents/skills/</code> or the repo's <code>.agents/skills/</code></td><td><a href="/blog/codex-skills-folder/">Codex</a></td></tr>
<tr><td>Gemini CLI</td><td><code>gemini skills install</code> or a folder in <code>~/.gemini/skills/</code></td><td><a href="/blog/gemini-cli-skills/">Gemini CLI</a></td></tr>
<tr><td>T3 Code</td><td>The Claude Code or Codex folders</td><td><a href="/blog/install-global-skills-t3-code/">T3 Code</a></td></tr>
</tbody>
</table>
<p>The format is the same everywhere (the open Agent Skills standard), so one skill folder can serve all of them. On a Mac, see <a href="/blog/install-claude-skills-mac/">installing skills on macOS</a>; on Windows, the <a href="/blog/install-claude-code-skills-windows/">Windows guide</a>.</p>

<h2>Step 2: global or project?</h2>
<ul>
<li><strong>Global (personal):</strong> <code>~/.claude/skills/&lt;skill-name&gt;/SKILL.md</code>. Available in every project on your machine. Pick this for skills you want everywhere, such as a writing or commit-message skill.</li>
<li><strong>Project:</strong> <code>.claude/skills/&lt;skill-name&gt;/SKILL.md</code> inside a repository. Commit it and everyone who clones the repo gets it. Pick this for skills tied to one codebase, and for cloud sessions, which can't see the global folder on your computer.</li>
</ul>
<p>The folder name should match the <code>name</code> in the skill's frontmatter, and the file must be called exactly <code>SKILL.md</code>.</p>

<h2>Method 1: install a skill from GitHub</h2>
<p>Most skills live on GitHub. There are three shapes of repository, each with its own command.</p>
<p><strong>The whole repository is one skill</strong> (<code>SKILL.md</code> sits at the top of the repo). Clone it straight into place:</p>
<pre><code>git clone --depth 1 https://github.com/OWNER/REPO.git ~/.claude/skills/skill-name</code></pre>
<p><strong>The skill is a sub-folder</strong> of a bigger repository, for example <code>skills/pdf/</code>. Clone to a temporary folder and copy only that folder:</p>
<pre><code>git clone --depth 1 https://github.com/OWNER/REPO.git /tmp/repo
cp -r /tmp/repo/skills/skill-name ~/.claude/skills/</code></pre>
<p><strong>A collection of many skills.</strong> Copy just the ones you want with the command above, or use the skills CLI (Method 3), which lets you pick from a list.</p>
<p>For a project install, replace <code>~/.claude/skills/</code> with <code>.claude/skills/</code> and run the command from the root of your repository. Every skill page on SkillNest shows the exact command for that skill, with the right sub-folder already filled in.</p>

<h2>Method 2: install from a plugin marketplace</h2>
<p>Some repositories ship a <code>.claude-plugin/marketplace.json</code>. That makes them a plugin marketplace: a bundle you install and update as a unit. Inside Claude Code:</p>
<pre><code>/plugin marketplace add OWNER/REPO
/plugin install plugin-name@marketplace-name</code></pre>
<p>Or from your shell:</p>
<pre><code>claude plugin marketplace add OWNER/REPO
claude plugin install plugin-name@marketplace-name</code></pre>
<p>Running <code>/plugin</code> on its own opens a panel where you can browse what the marketplace offers. Plugin skills are namespaced: they run as <code>/plugin-name:skill-name</code>. SkillNest marks repositories that ship a marketplace with a "Plugin marketplace" label.</p>

<h2>Method 3: the skills CLI (one skill, several agents)</h2>
<p>The open-source <code>skills</code> command-line tool installs from a GitHub repository into the agents you pick, including Claude Code, Codex, Cursor and Gemini CLI. It needs Node.js.</p>
<pre><code>npx skills add OWNER/REPO --list                                  # see what's inside
npx skills add OWNER/REPO --skill skill-name                      # one skill, into this project
npx skills add OWNER/REPO --skill skill-name -g -a claude-code    # globally, Claude Code only</code></pre>
<p><code>-g</code> installs globally instead of into the current project, and <code>-a</code> picks the agent. Without <code>-a</code> it asks.</p>

<h2>Method 4: upload a ZIP to claude.ai or Claude Desktop</h2>
<p>The chat apps don't read folders on your disk. Zip the skill folder (the folder itself, not just its contents), then go to <strong>Customize &gt; Skills</strong>, click <strong>+</strong>, then <strong>+ Create skill</strong> and <strong>Upload a skill</strong>. Code execution has to be on for skills to run. Full walkthrough, including the ZIP mistakes that make uploads fail: <a href="/blog/install-skills-claude-ai-desktop/">install skills in claude.ai and Claude Desktop</a>.</p>
<p>Skills you enable on claude.ai also show up in Claude Code (v2.1.273 or later) when you sign in with the same account. Run <code>/skills</code> and look for the <code>claude.ai sync</code> group.</p>

<h2>Step 3: check that it loaded</h2>
<ol>
<li>In Claude Code, run <code>/skills</code>. Your skill should be in the list.</li>
<li>Run it directly with <code>/skill-name</code>, or ask for the task it describes and watch Claude pick it up.</li>
<li>New skills load without a restart. The exception: if the skills folder itself didn't exist when the session started, run <code>/reload-skills</code>.</li>
</ol>
<p>Not listed? Work through <a href="/blog/claude-code-skill-not-loading/">10 reasons a skill doesn't load</a>, or paste the file into the <a href="/tools/skill-md-validator/">SKILL.md validator</a>. Listed but never used? See <a href="/blog/claude-code-skill-not-triggering/">why a skill doesn't trigger</a>.</p>

<h2>Before you install: read what you're installing</h2>
<p>A skill is instructions plus, often, scripts that run with your permissions. Open its folder on GitHub and read <code>SKILL.md</code> and anything in <code>scripts/</code> or <code>hooks/</code> first. Every skill on SkillNest has an automated <a href="/safety/">safety scan</a> that flags remote scripts piped into a shell, auto-running hooks, credential access and similar patterns.</p>
""",
        "faq": [
            ("How do I install a Claude skill from GitHub?",
             "Clone the repository into ~/.claude/skills/skill-name with git clone --depth 1. If the skill is a sub-folder of a bigger repository, clone it to a temporary folder and copy only that sub-folder into ~/.claude/skills/. Claude Code picks it up without a restart."),
            ("Where are Claude Code skills stored?",
             "Personal skills live in ~/.claude/skills/<skill-name>/SKILL.md and work in every project. Project skills live in .claude/skills/<skill-name>/SKILL.md inside a repository and are shared with anyone who clones it."),
            ("How do I install a Claude skill globally?",
             "Put the skill folder in ~/.claude/skills/ in your home folder. Skills there are available in every project on that machine. With the skills CLI, add -g to install globally."),
            ("Do I need to restart Claude Code after installing a skill?",
             "No. Claude Code watches its skills folders and loads new or edited skills in the current session. Only if the skills folder itself was created after the session started do you need to run /reload-skills."),
            ("Can I install a skill on claude.ai?",
             "Yes. Zip the skill folder, then upload it in Customize > Skills on claude.ai or in the Claude desktop app. Code execution must be turned on for skills to run."),
        ],
    },
    {
        "slug": "install-skills-claude-ai-desktop",
        "title": "Install custom skills in claude.ai and Claude Desktop (ZIP upload)",
        "seo_title": "Install Skills in claude.ai & Claude Desktop (ZIP Upload)",
        "description": "Upload a custom skill to claude.ai or Claude Desktop: turn on code execution, zip the folder correctly, upload in Customize > Skills, fix failed uploads.",
        "date": UPDATED,
        "cluster": "install",
        "html": """
<p>claude.ai and the Claude desktop app don't read skill folders from your disk the way Claude Code does. You upload each skill as a ZIP file, and it's stored with your Claude account. Here is the whole flow, and the mistakes that cause most failed uploads.</p>

<h2>1. Turn on code execution</h2>
<p>Skills run inside Claude's code execution environment, so it has to be on.</p>
<ul>
<li><strong>Free, Pro and Max:</strong> open <strong>Settings &gt; Capabilities</strong> and turn on <strong>Code execution and file creation</strong> (called <strong>Create and edit files</strong> in the newer settings layout).</li>
<li><strong>Team and Enterprise:</strong> an owner enables it in <strong>Organization settings &gt; Plugins &amp; skills</strong>, on the <strong>Policy</strong> tab. If you don't see the Skills page, ask your owner.</li>
</ul>

<h2>2. Zip the folder, not its contents</h2>
<p>This is where most uploads go wrong. Claude looks for <code>&lt;skill-name&gt;/SKILL.md</code> inside the archive, so the skill folder must be the top level of the ZIP:</p>
<pre><code>my-skill.zip
└── my-skill/
    ├── SKILL.md
    └── scripts/ ...        correct

my-skill.zip
├── SKILL.md                wrong: zipped the contents, not the folder
└── scripts/ ...</code></pre>
<ul>
<li><strong>Mac:</strong> in Finder, right-click the skill folder and choose <strong>Compress "my-skill"</strong>.</li>
<li><strong>Windows:</strong> right-click the folder and choose <strong>Compress to ZIP file</strong> (Windows 11) or <strong>Send to &gt; Compressed (zipped) folder</strong>.</li>
<li><strong>Terminal:</strong> from the folder that contains the skill, run <code>zip -r my-skill.zip my-skill</code>.</li>
</ul>
<p>Downloaded a skill from GitHub with <strong>Code &gt; Download ZIP</strong>? That archive contains the whole repository inside a <code>repo-main/</code> folder. Unzip it, find the folder that holds <code>SKILL.md</code>, and zip that folder on its own.</p>

<h2>3. Check the description length</h2>
<p>claude.ai limits a skill's <code>description</code> to <strong>200 characters</strong>. The Agent Skills standard allows 1,024, so skills written for Claude Code often have longer descriptions. Shorten it in <code>SKILL.md</code> before zipping, keeping what the skill does and when to use it. The <a href="/tools/skill-md-validator/">SKILL.md validator</a> checks the frontmatter for you.</p>

<h2>4. Upload it</h2>
<ol>
<li>Go to <strong>Customize &gt; Skills</strong>.</li>
<li>Click the <strong>+</strong> button, then <strong>+ Create skill</strong>.</li>
<li>Choose <strong>Upload a skill</strong> and pick your ZIP.</li>
<li>The skill appears in your list with a toggle. Make sure it's on.</li>
</ol>
<p>Uploaded skills are private to your account. On Team and Enterprise plans you can share them with colleagues if an owner has turned sharing on.</p>

<h2>5. Use it</h2>
<p>You don't call a skill by name in chat. Ask for the task it describes and Claude loads it when the request matches the skill's description. If it never kicks in, the description is usually too vague: see <a href="/blog/claude-code-skill-not-triggering/">why a skill doesn't trigger</a>.</p>

<h2>Upload failed? Check these</h2>
<ul>
<li><strong>Wrong ZIP structure:</strong> <code>SKILL.md</code> at the root of the ZIP instead of inside the skill folder.</li>
<li><strong>Folder name doesn't match the skill name:</strong> the folder must be named like the <code>name</code> field.</li>
<li><strong>The file is missing or misnamed:</strong> it must be <code>SKILL.md</code>, not <code>skill.md.txt</code> or a README.</li>
<li><strong>Invalid characters</strong> in the name or description, or a description over 200 characters.</li>
<li><strong>The ZIP is too large:</strong> remove sample data, images and build output the skill doesn't need.</li>
</ul>

<h2>Already use Claude Code too?</h2>
<p>Skills you enable on claude.ai sync to Claude Code v2.1.273 or later when you sign in with the same account: they show under <code>claude.ai sync</code> in <code>/skills</code>. The sync is one-way and doesn't run when Claude Code uses an API key or a cloud provider. For installing directly into Claude Code, see <a href="/blog/how-to-install-claude-skills/">how to install Claude skills</a>.</p>
""",
        "faq": [
            ("How do I upload a skill to claude.ai?",
             "Turn on code execution in Settings > Capabilities, zip the skill folder so the folder itself is the top level of the archive, then go to Customize > Skills, click +, choose + Create skill and Upload a skill, and select the ZIP."),
            ("Why does my skill upload fail on claude.ai?",
             "The usual causes are a ZIP with SKILL.md at its root instead of inside the skill folder, a folder name that doesn't match the skill name, a missing or misnamed SKILL.md, invalid characters, a description over 200 characters, or a ZIP that is too large."),
            ("Do claude.ai skills work in Claude Code?",
             "Yes. Skills you enable on claude.ai sync to Claude Code v2.1.273 or later when you sign in with the same Claude account. They appear under claude.ai sync when you run /skills."),
            ("Which Claude plans support custom skills?",
             "Skills are available on Free, Pro and Max plans as well as Team and Enterprise. On Team and Enterprise an owner has to enable them in Organization settings first."),
        ],
    },
    {
        "slug": "install-claude-skills-vscode",
        "title": "How to install Claude skills in VS Code (Claude Code and Copilot)",
        "seo_title": "How to Install Claude Skills in VS Code (Claude & Copilot)",
        "description": "Install skills in VS Code for the Claude Code extension or GitHub Copilot agent mode: which folders each reads, global vs workspace, and how to check.",
        "date": UPDATED,
        "cluster": "install",
        "html": """
<p>"Skills in VS Code" can mean two different agents: Anthropic's <strong>Claude Code extension</strong>, or <strong>GitHub Copilot</strong> in agent mode. Both use the same <code>SKILL.md</code> format, but they read different folders. Here's how to install for each, and how to install once for both.</p>

<h2>Claude Code extension in VS Code</h2>
<p>The Claude Code extension uses the same skills as Claude Code in the terminal, from the same folders:</p>
<ul>
<li><strong>Every project:</strong> <code>~/.claude/skills/&lt;skill-name&gt;/SKILL.md</code></li>
<li><strong>This workspace only:</strong> <code>.claude/skills/&lt;skill-name&gt;/SKILL.md</code> in the folder you opened</li>
</ul>
<p>Open the integrated terminal (<strong>View &gt; Terminal</strong>) and install from GitHub:</p>
<pre><code># every project
git clone --depth 1 https://github.com/OWNER/REPO.git ~/.claude/skills/skill-name

# this workspace only (run from the workspace root)
git clone --depth 1 https://github.com/OWNER/REPO.git .claude/skills/skill-name</code></pre>
<p>If the skill is a sub-folder of a larger repository, clone to a temporary folder and copy that sub-folder instead; <a href="/blog/how-to-install-claude-skills/">the install guide</a> shows the commands. Then type <code>/skills</code> in the Claude panel to confirm it's listed, or call it with <code>/skill-name</code>.</p>

<h2>GitHub Copilot in VS Code (agent mode)</h2>
<p>Copilot reads skills from these folders:</p>
<table>
<thead><tr><th>Scope</th><th>Folders Copilot reads</th></tr></thead>
<tbody>
<tr><td>Workspace</td><td><code>.github/skills/</code>, <code>.claude/skills/</code>, <code>.agents/skills/</code></td></tr>
<tr><td>Personal</td><td><code>~/.copilot/skills/</code>, <code>~/.claude/skills/</code>, <code>~/.agents/skills/</code></td></tr>
</tbody>
</table>
<p>So a skill you already installed for Claude Code in <code>~/.claude/skills/</code> or <code>.claude/skills/</code> is picked up by Copilot as well.</p>
<p>To see and manage skills, run <strong>Chat: Open Customizations</strong> from the Command Palette and select <strong>Skills</strong>, or type <code>/</code> in the chat input to see what's available. Skills appear in agent mode; Copilot decides when one is relevant, or you pick it from the <code>/</code> menu.</p>
<p>The Customizations editor can also install skills from a marketplace feed (in preview at the time of writing): open it, choose <strong>Browse</strong>, search with <code>@type:skill</code>, then <strong>Install</strong> to a user or workspace location.</p>

<h2>One install for both agents</h2>
<p>Put the skill in <code>~/.claude/skills/</code> (every project) or <code>.claude/skills/</code> (this repo). Both the Claude Code extension and Copilot read those folders, so there's nothing to copy twice. If you also use Codex or Cursor, the <a href="/blog/install-agent-skills-cursor-codex-claude-code/">skills CLI</a> links one copy into each agent.</p>

<h2>Not showing up?</h2>
<ul>
<li>Check the path: the file must be <code>skills/&lt;skill-name&gt;/SKILL.md</code>, not <code>skills/SKILL.md</code> and not nested one folder too deep (common after unzipping).</li>
<li>Check the frontmatter with the <a href="/tools/skill-md-validator/">SKILL.md validator</a>: the opening <code>---</code> must be the first line.</li>
<li>For Claude Code, run <code>/reload-skills</code> if the skills folder was created after the session started. More in <a href="/blog/claude-code-skill-not-loading/">10 reasons a skill doesn't load</a>.</li>
</ul>
""",
        "faq": [
            ("Where does VS Code look for Claude skills?",
             "The Claude Code extension reads ~/.claude/skills/ for every project and .claude/skills/ in the open workspace. GitHub Copilot in agent mode reads .github/skills/, .claude/skills/ and .agents/skills/ in the workspace, and ~/.copilot/skills/, ~/.claude/skills/ and ~/.agents/skills/ in your home folder."),
            ("Can Copilot use Claude Code skills?",
             "Yes. Copilot in VS Code reads the .claude/skills/ and ~/.claude/skills/ folders, so a skill installed for Claude Code there is available to Copilot too."),
            ("How do I see installed skills in VS Code?",
             "In the Claude Code panel, type /skills. For Copilot, run Chat: Open Customizations from the Command Palette and select Skills, or type / in the chat input."),
        ],
    },
    {
        "slug": "codex-skills-folder",
        "title": "Codex skills folder: where to put skills and how to install them",
        "seo_title": "Codex Skills Folder: Where to Put Skills & How to Install",
        "description": "Where Codex looks for skills (~/.agents/skills and .agents/skills), how to install from GitHub or with $skill-installer, and how to call a skill.",
        "date": UPDATED,
        "cluster": "install",
        "html": """
<p>Codex (the CLI, the IDE extension and the Codex app) uses the same <code>SKILL.md</code> skill format as Claude Code, but reads skills from its own folders. Here's where they go and the quickest ways to install one.</p>

<h2>Where Codex looks for skills</h2>
<table>
<thead><tr><th>Scope</th><th>Folder</th><th>Use it for</th></tr></thead>
<tbody>
<tr><td>Repository</td><td><code>.agents/skills/</code> in the folder where you start Codex, its parent folders, and the repo root</td><td>Skills for one codebase, committed for the team</td></tr>
<tr><td>User</td><td><code>~/.agents/skills/</code></td><td>Your own skills, in every repository</td></tr>
<tr><td>Admin</td><td><code>/etc/codex/skills</code></td><td>Machine- or container-wide skills</td></tr>
<tr><td>System</td><td>Bundled with Codex</td><td>Built-ins such as <code>skill-creator</code> and <code>skill-installer</code></td></tr>
</tbody>
</table>
<p>Inside a repository, Codex scans <code>.agents/skills</code> in every directory from where you launched it up to the repository root, so a monorepo package can carry its own skills. Some older guides, and older Codex versions, use <code>~/.codex/skills</code> for user skills; the current Codex docs list <code>~/.agents/skills</code>.</p>

<h2>Install a skill from GitHub</h2>
<pre><code># the whole repo is one skill
git clone --depth 1 https://github.com/OWNER/REPO.git ~/.agents/skills/skill-name

# the skill is a sub-folder of a bigger repo
git clone --depth 1 https://github.com/OWNER/REPO.git /tmp/repo
mkdir -p ~/.agents/skills
cp -r /tmp/repo/skills/skill-name ~/.agents/skills/</code></pre>
<p>For a repository skill, use <code>.agents/skills/</code> from the repo root instead of <code>~/.agents/skills/</code>. Codex detects new skills automatically; if one doesn't appear, restart Codex.</p>

<h2>Or let Codex install it</h2>
<p>Codex ships with a <code>skill-installer</code> skill. Mention it and say what you want, for example <code>$skill-installer linear</code>, or ask it to download a skill from a repository. You can also install with the open-source skills CLI, which works for several agents at once:</p>
<pre><code>npx skills add OWNER/REPO --skill skill-name -a codex</code></pre>

<h2>Use a skill in Codex</h2>
<ul>
<li><strong>Explicitly:</strong> type <code>$</code> to mention a skill by name, or run <code>/skills</code> to pick one.</li>
<li><strong>Automatically:</strong> Codex chooses a skill when your task matches its <code>description</code>. Codex sees each skill's name, description and path up front, and only reads the full <code>SKILL.md</code> when it uses the skill.</li>
</ul>
<p>With many skills installed, Codex shortens descriptions and may leave some out of its initial list, so keep descriptions short and specific.</p>

<h2>Share skills between Codex and Claude Code</h2>
<p>Claude Code reads <code>~/.claude/skills/</code>, Codex reads <code>~/.agents/skills/</code>. To keep one copy, either copy the folder to both places or link it:</p>
<pre><code>ln -s ~/.claude/skills/skill-name ~/.agents/skills/skill-name</code></pre>
<p>Or use the skills CLI, which keeps one copy and links it into each agent you choose. More on that in <a href="/blog/install-agent-skills-cursor-codex-claude-code/">3 ways to install a skill</a>. Running Codex and Claude side by side in T3 Code? See <a href="/blog/install-global-skills-t3-code/">global skills in T3 Code</a>.</p>
""",
        "faq": [
            ("Where is the Codex skills folder?",
             "Personal Codex skills go in ~/.agents/skills/<skill-name>/SKILL.md. Repository skills go in .agents/skills/ inside the repo; Codex scans that folder from where you start it up to the repository root. Older guides and versions use ~/.codex/skills."),
            ("How do I use a skill in Codex?",
             "Type $ to mention a skill by name or run /skills to choose one. Codex can also pick a skill on its own when your task matches the skill's description."),
            ("Can Codex use Claude Code skills?",
             "Yes, the format is the same SKILL.md standard. Copy or symlink the folder from ~/.claude/skills/ into ~/.agents/skills/, or install with the skills CLI for both agents."),
        ],
    },
    {
        "slug": "gemini-cli-skills",
        "title": "Gemini CLI skills: install from GitHub, link or copy a folder",
        "seo_title": "Gemini CLI Skills: Install from GitHub, Link or Copy",
        "description": "Install skills in Gemini CLI with gemini skills install, link a local folder or copy it into ~/.gemini/skills. Scopes, enable/disable, Claude skills.",
        "date": UPDATED,
        "cluster": "install",
        "html": """
<p>Gemini CLI supports the same open Agent Skills format as Claude Code: a folder with a <code>SKILL.md</code>. Most Claude skills work in Gemini CLI as they are. It also has its own <code>gemini skills</code> command, which makes installing from GitHub a one-liner.</p>

<h2>Where Gemini CLI looks for skills</h2>
<ul>
<li><strong>User skills</strong> (every project): <code>~/.gemini/skills/</code>, or the <code>~/.agents/skills/</code> alias</li>
<li><strong>Workspace skills</strong> (one project): <code>.gemini/skills/</code>, or the <code>.agents/skills/</code> alias</li>
<li><strong>Extension skills:</strong> bundled inside Gemini CLI extensions</li>
</ul>

<h2>Install from GitHub</h2>
<pre><code># the whole repo is one skill (installs to your user skills)
gemini skills install https://github.com/OWNER/REPO.git

# one skill from a sub-folder of a bigger repo
gemini skills install https://github.com/OWNER/REPO.git --path skills/skill-name

# into the current project instead
gemini skills install https://github.com/OWNER/REPO.git --scope workspace</code></pre>
<p>By default <code>gemini skills install</code> installs to your user profile; <code>--scope workspace</code> puts it in the project.</p>

<h2>Link a folder you're working on</h2>
<p>If you write your own skills, or keep a clone of a skills repo, link it instead of copying, so edits show up straight away:</p>
<pre><code>gemini skills link /path/to/my-skills-repo</code></pre>
<p>It finds every <code>SKILL.md</code> in that folder and creates links in your user skills directory. Add <code>--scope workspace</code> to link into the project.</p>

<h2>Or copy the folder by hand</h2>
<pre><code>mkdir -p ~/.gemini/skills
cp -r /path/to/skill-name ~/.gemini/skills/</code></pre>

<h2>Manage and use skills</h2>
<pre><code>gemini skills uninstall skill-name
gemini skills enable skill-name
gemini skills disable skill-name</code></pre>
<p>Inside a session, <code>/skills</code> lists what's available. Gemini CLI puts each skill's name and description in its prompt; when a task matches, it asks your permission before activating the skill and loading its full instructions. If <code>/skills</code> or <code>gemini skills</code> isn't available, update Gemini CLI: <code>npm install -g @google/gemini-cli@latest</code>.</p>

<h2>Using Claude skills in Gemini CLI</h2>
<p>Skills that are pure instructions usually work unchanged. Check two things in skills written for Claude Code: Claude-specific frontmatter fields (such as <code>allowed-tools</code>) may not be honoured, so don't rely on them for safety, and instructions that name Claude Code commands like <code>/plugin</code> won't apply. Skills with scripts work as long as the script's runtime (Python, Node) is installed. Every skill on SkillNest shows a <a href="/safety/">safety scan</a> and whether it ships scripts.</p>
<p>Installing the same skill in Claude Code too? The <a href="/blog/install-agent-skills-cursor-codex-claude-code/">skills CLI</a> can set it up for both from one command, or see <a href="/blog/how-to-install-claude-skills/">all install methods</a>.</p>
""",
        "faq": [
            ("How do I install a skill in Gemini CLI?",
             "Run gemini skills install with the repository URL, for example gemini skills install https://github.com/OWNER/REPO.git. Add --path for a skill in a sub-folder and --scope workspace to install it into the current project."),
            ("Where are Gemini CLI skills stored?",
             "User skills are in ~/.gemini/skills/ (or the ~/.agents/skills/ alias) and workspace skills in .gemini/skills/ (or .agents/skills/) inside the project."),
            ("Do Claude skills work in Gemini CLI?",
             "Most do, because both use the open Agent Skills SKILL.md format. Claude-specific frontmatter fields may not be honoured, and instructions that reference Claude Code commands won't apply."),
        ],
    },
    {
        "slug": "install-claude-skills-mac",
        "title": "How to install Claude skills on Mac (Terminal or Finder)",
        "seo_title": "How to Install Claude Skills on Mac (Terminal or Finder)",
        "description": "Install Claude Code skills on macOS: open the hidden ~/.claude/skills folder in Finder, install from GitHub in Terminal, and avoid nested folders.",
        "date": UPDATED,
        "cluster": "install",
        "html": """
<p>On a Mac, Claude Code reads your personal skills from <code>~/.claude/skills/</code>, a folder inside your home folder that Finder hides by default. You can install skills from Terminal in one command, or by dragging folders in Finder. Both are below.</p>

<h2>Option 1: Terminal (fastest)</h2>
<p>Open <strong>Terminal</strong> (Spotlight, type "Terminal"). Make sure the skills folder exists, then clone the skill into it:</p>
<pre><code>mkdir -p ~/.claude/skills
git clone --depth 1 https://github.com/OWNER/REPO.git ~/.claude/skills/skill-name</code></pre>
<p>If the skill is a sub-folder of a bigger repository:</p>
<pre><code>git clone --depth 1 https://github.com/OWNER/REPO.git /tmp/repo
cp -r /tmp/repo/skills/skill-name ~/.claude/skills/</code></pre>
<p>No <code>git</code>? The first time you run it, macOS offers to install the Command Line Tools. Accept, then run the command again. Every skill page on SkillNest shows the exact command with the right path.</p>

<h2>Option 2: Finder (no Terminal)</h2>
<ol>
<li>On the skill's GitHub page, click <strong>Code &gt; Download ZIP</strong>. Safari unzips it into Downloads.</li>
<li>Open the unzipped folder and find the folder that contains <code>SKILL.md</code>. In a single-skill repo it's the top folder (named like <code>repo-main</code>; rename it to the skill's name). In a collection it's a sub-folder such as <code>skills/pdf</code>.</li>
<li>In Finder, press <strong>Cmd+Shift+G</strong>, type <code>~/.claude/skills</code> and press Return. If Finder says the folder doesn't exist, run <code>mkdir -p ~/.claude/skills</code> in Terminal once, or show hidden files with <strong>Cmd+Shift+.</strong> and create it inside <code>.claude</code>.</li>
<li>Drag the skill folder into <code>~/.claude/skills</code>.</li>
</ol>
<p>The result must be <code>~/.claude/skills/skill-name/SKILL.md</code>. The most common mistake on a Mac is one folder too many, like <code>~/.claude/skills/repo-main/repo-main/SKILL.md</code>, which happens when the ZIP is unzipped twice or the outer folder is dragged in.</p>

<h2>For one project only</h2>
<p>Put the skill in <code>.claude/skills/</code> inside the project folder instead. In Finder that folder is hidden too: press <strong>Cmd+Shift+.</strong> to show hidden files. Project skills are shared with anyone who clones the repository.</p>

<h2>Check that it loaded</h2>
<ol>
<li>Start Claude Code in Terminal with <code>claude</code>, or open the Claude panel in VS Code.</li>
<li>Run <code>/skills</code>. Your skill should be listed. Skills added during a session load straight away; if <code>~/.claude/skills</code> itself was new, run <code>/reload-skills</code>.</li>
<li>Run it with <code>/skill-name</code>, or ask for the task it describes.</li>
</ol>
<p>Not listed? See <a href="/blog/claude-code-skill-not-loading/">10 reasons a skill doesn't load</a>. Using the Claude desktop app rather than Claude Code? Desktop skills are uploaded as a ZIP instead: <a href="/blog/install-skills-claude-ai-desktop/">install skills in Claude Desktop</a>. On Windows, follow the <a href="/blog/install-claude-code-skills-windows/">Windows guide</a>.</p>
""",
        "faq": [
            ("Where is the Claude skills folder on Mac?",
             "Personal Claude Code skills are in ~/.claude/skills in your home folder, which is /Users/your-name/.claude/skills. Finder hides it; press Cmd+Shift+G and type ~/.claude/skills to open it."),
            ("How do I show the hidden .claude folder in Finder?",
             "Press Cmd+Shift+. (period) in a Finder window to show hidden files and folders, or press Cmd+Shift+G and type the path directly."),
            ("Does the Claude desktop app use ~/.claude/skills on Mac?",
             "No. That folder is for Claude Code. In the Claude desktop app you upload skills as a ZIP in Customize > Skills."),
        ],
    },
]

INSTALL_HUB_SLUG = "how-to-install-claude-skills"
