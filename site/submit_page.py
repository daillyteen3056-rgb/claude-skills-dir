"""/submit/ page: paste a GitHub link, get an instant check, submit with one click.

Everything runs in the visitor's browser (GitHub's public API + raw files), so there is
no backend. The final step opens a pre-filled GitHub issue on claude-skills-dir.
"""
from __future__ import annotations

import json

from validator_page import VALIDATE_JS

REPO = "skillnest-dev/claude-skills-dir"
CATEGORIES = ["development", "design", "content-creation", "research", "document-processing", "automation",
              "integrations", "security", "business", "charts", "game-dev", "lifestyle", "meta", "reference", "other"]

CSS = """<style>
.sub-box{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:22px;margin:18px 0}
.sub-row{display:flex;gap:10px;flex-wrap:wrap}
.sub-row input[type=url],.sub-box select,.sub-box textarea{flex:1;min-width:240px;background:var(--bg);color:var(--fg);border:1px solid var(--border);border-radius:10px;padding:12px 14px;font:inherit}
.sub-box textarea{width:100%;min-height:70px;margin-top:8px}
.sub-btn{background:var(--accent);color:#fff;border:0;border-radius:10px;padding:12px 20px;font-weight:600;cursor:pointer;font:inherit}
.sub-btn[disabled]{opacity:.5;cursor:default}
.sub-steps{list-style:none;margin:14px 0 0;padding:0}
.sub-steps li{padding:8px 0;border-top:1px solid var(--border);font-size:14px;display:flex;gap:10px}
.sub-steps li:first-child{border-top:0}
.sub-steps .ic{width:20px;flex:none;text-align:center}
.sub-steps .d{color:var(--muted);font-size:13px;display:block;margin-top:2px}
.lv-error .ic{color:#fca5a5}.lv-warn .ic{color:#fcd34d}.lv-ok .ic{color:#86efac}.lv-info .ic{color:var(--muted)}
.sub-card{border:1px solid var(--border);border-radius:12px;padding:16px;margin-top:14px}
.sub-card h3{margin:0 0 4px;font-size:18px}
.sub-muted{color:var(--muted);font-size:13px}
#sub-final{display:none}
</style>"""

HTML = """<div class="wrap" style="max-width:820px">
<section class="hero" style="padding:48px 0 8px">
<h1>Submit a skill</h1>
<p>Paste your GitHub link. We check the skill in your browser right now, then you send it with one click.</p>
</section>

<div class="sub-box">
<label for="sub-url" style="font-weight:600;display:block;margin-bottom:8px">GitHub URL of the repo or skill folder</label>
<div class="sub-row">
<input id="sub-url" type="url" placeholder="https://github.com/you/your-skill" autocomplete="off" spellcheck="false">
<button id="sub-go" class="sub-btn">Check skill</button>
</div>
<p class="sub-muted" style="margin:8px 0 0">Works for a single skill, a folder inside a repo (<code>/tree/main/skills/x</code>) or a whole collection. Public repos only.</p>
<ul id="sub-out" class="sub-steps"></ul>
</div>

<div id="sub-final" class="sub-box">
<div id="sub-card"></div>
<label for="sub-cat" style="font-weight:600;display:block;margin:16px 0 6px">Category</label>
<select id="sub-cat">__CATS__</select>
<label for="sub-note" style="font-weight:600;display:block;margin:16px 0 0">Anything we should know? <span class="sub-muted">(optional)</span></label>
<textarea id="sub-note" placeholder="What it does in one line, who it's for, anything special about installing it"></textarea>
<div class="sub-row" style="margin-top:14px;align-items:center">
<button id="sub-send" class="sub-btn">Submit on GitHub &rarr;</button>
<span class="sub-muted">Opens a pre-filled issue. Review it and press <b>Create</b>. Listings usually go live within a few days.</span>
</div>
</div>

<section class="detail" style="display:block;padding:10px 0 50px">
<h2>What happens next</h2>
<ul style="margin-left:20px">
<li>We read the skill and add it to the directory with install commands for Claude Code, Codex and the skills CLI.</li>
<li>Every listed skill gets an automated <a href="/safety/">safety scan</a>, re-run weekly. Its result shows on your page.</li>
<li>Once it's live, add the <a href="/badge/">SkillNest badge</a> to your README.</li>
</ul>
<h2 style="margin-top:28px">Before you submit</h2>
<p><strong>Check it locally.</strong> <a href="/skills/skill-doctor/">skill-doctor</a> finds the silent problems that stop a skill from loading or triggering, or paste a single file into the <a href="/tools/skill-md-validator/">SKILL.md Validator</a>.</p>
<p style="margin-top:10px"><strong>Then tell people.</strong> <a href="/skills/humblebrag/">humblebrag</a> turns your skill into launch posts for Reddit, Show HN, Product Hunt and X that follow each community's rules.</p>
<p style="margin-top:10px" class="sub-muted">No GitHub account? Email <a href="mailto:hi@skillnest.dev">hi@skillnest.dev</a> with the link. You can also <a href="https://github.com/__REPO__/issues/new?labels=submission" rel="noopener">open an issue</a> or a pull request on <a href="https://github.com/__REPO__" rel="noopener">__REPO__</a> directly.</p>
</section>
</div>"""

UI_JS = r"""
(function(){
var REPO="__REPO__", $=function(id){return document.getElementById(id)};
var out=$("sub-out"), go=$("sub-go"), state=null, listed=null;
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}
function step(level,title,detail){var ic={error:"✕",warn:"!",ok:"✓",info:"•",run:"…"}[level]||"•";
  var li=document.createElement("li");li.className="lv-"+level;
  li.innerHTML='<span class="ic">'+ic+'</span><span>'+esc(title)+(detail?'<span class="d">'+detail+'</span>':'')+'</span>';
  out.appendChild(li);return li}
function parse(u){var m=String(u).trim().match(/^(?:https?:\/\/)?(?:www\.)?github\.com\/([\w.-]+)\/([\w.-]+?)(?:\.git)?(?:\/(?:tree|blob)\/([^\/]+)(?:\/(.*?))?)?\/?(?:[?#].*)?$/i);
  return m?{owner:m[1],repo:m[2],ref:m[3]||"",path:(m[4]||"").replace(/\/SKILL\.md$/i,"").replace(/\/$/,"")}:null}
async function gh(path){var r=await fetch("https://api.github.com/"+path,{headers:{Accept:"application/vnd.github+json"}});
  if(r.status===403||r.status===429)throw new Error("rate");if(r.status===404)throw new Error("404");if(!r.ok)throw new Error("http "+r.status);return r.json()}
async function loadListed(){if(listed)return listed;try{var r=await fetch("/api/v1/skills.json");var j=await r.json();var arr=Array.isArray(j)?j:(j.skills||[]);
  listed={};arr.forEach(function(s){var k=String(s.repo_url||"").toLowerCase().replace(/\/$/,"");if(k)listed[k]=s})}catch(e){listed={}}return listed}
function riskNotes(paths,base){var p=paths.filter(function(x){return !base||x.indexOf(base+"/")===0||x===".mcp.json"||x.indexOf(".claude-plugin/")===0||x.indexOf("hooks/")===0});
  var notes=[];var scripts=p.filter(function(x){return /\.(py|sh|js|mjs|ts|rb|ps1|go)$/i.test(x)&&!/(^|\/)(node_modules|tests?|examples?)\//.test(x)});
  if(scripts.length)notes.push(["info","Ships "+scripts.length+" script"+(scripts.length>1?"s":""),"Code that runs on users' machines. Our weekly safety scan reads it after listing."]);
  else notes.push(["ok","Instructions only","No scripts, which makes the safety review quick."]);
  if(p.some(function(x){return /(^|\/)hooks\/hooks\.json$/.test(x)}))notes.push(["warn","Includes hooks","Hooks run commands automatically. Say what they do in your README so users trust them."]);
  if(p.some(function(x){return /(^|\/)\.mcp\.json$/.test(x)}))notes.push(["info","Bundles an MCP server",""]);
  if(!p.some(function(x){return /(^|\/)(LICENSE|LICENSE\.md|LICENSE\.txt|COPYING)$/i.test(x)}))notes.push(["warn","No LICENSE file found","Add one (MIT is common) so people know they can use it. Unlicensed skills rank lower."]);
  return notes}
async function check(){
  out.innerHTML="";$("sub-final").style.display="none";state=null;
  var u=parse($("sub-url").value);
  if(!u){step("error","That doesn't look like a GitHub link","Use the form https://github.com/owner/repo or a folder link inside it.");return}
  go.disabled=true;var s1=step("run","Reading "+u.owner+"/"+u.repo+" …");
  try{
    var repo=await gh("repos/"+u.owner+"/"+u.repo);
    if(repo.private){s1.remove();step("error","This repo is private","Make it public first: we only list skills anyone can install.");return}
    var ref=u.ref||repo.default_branch;
    var tree=await gh("repos/"+u.owner+"/"+u.repo+"/git/trees/"+encodeURIComponent(ref)+"?recursive=1");
    var paths=(tree.tree||[]).filter(function(t){return t.type==="blob"}).map(function(t){return t.path});
    var skills=paths.filter(function(p){return /(^|\/)SKILL\.md$/.test(p)&&!/(^|\/)(node_modules|\.git|tests?|examples?|templates?)\//.test(p)&&(!u.path||p===u.path+"/SKILL.md"||p.indexOf(u.path+"/")===0)});
    s1.remove();
    step("ok",repo.full_name+" · "+(repo.stargazers_count||0).toLocaleString()+" ★",esc(repo.description||"No repo description yet. Add one on GitHub, it becomes your listing summary."));
    if(repo.archived)step("warn","Repository is archived","Archived repos are listed with a warning. Unarchive it if it's still maintained.");
    if(!skills.length){var other=paths.filter(function(p){return /skill\.md$/i.test(p)}).slice(0,3);
      step("error","No SKILL.md found"+(u.path?" in "+u.path:""),other.length?"Found "+esc(other.join(", "))+": the file must be named exactly <code>SKILL.md</code> (case-sensitive).":"Each skill needs a folder with a <code>SKILL.md</code> file that starts with name/description frontmatter. <a href=\"/tools/skill-md-validator/\">See the format</a>.");return}
    var main=skills.slice().sort(function(a,b){return a.split("/").length-b.split("/").length})[0];
    var folder=main.indexOf("/")>-1?main.replace(/\/SKILL\.md$/,"").split("/").pop():u.repo;
    step(skills.length>1?"ok":"ok",skills.length>1?skills.length+" skills found":"Found "+main,skills.length>1?"We'll list it as a collection. Checked: <code>"+esc(main)+"</code>":"");
    var raw=await fetch("https://raw.githubusercontent.com/"+u.owner+"/"+u.repo+"/"+encodeURIComponent(ref)+"/"+main.split("/").map(encodeURIComponent).join("/"));
    var text=raw.ok?await raw.text():"";
    var res=validateSkill(text,folder,"SKILL.md");var errs=0;
    res.forEach(function(r){if(r.level==="error")errs++;step(r.level,r.title,esc(r.detail))});
    riskNotes(paths,u.path).forEach(function(n){step(n[0],n[1],n[2])});
    var L=await loadListed();var keyRepo=("https://github.com/"+u.owner+"/"+u.repo).toLowerCase();
    var hit=L[keyRepo]||Object.keys(L).filter(function(k){return k.indexOf(keyRepo+"/")===0}).map(function(k){return L[k]})[0];
    if(hit){step("info","Already listed","It's live at <a href=\"/skills/"+esc(hit.slug)+"/\">/skills/"+esc(hit.slug)+"/</a>. Submit again only to update the listing.")}
    var name=(text.match(/^name:\s*["']?([^"'\n]+)/m)||[])[1]||folder;
    var desc=(text.match(/^description:\s*["']?([^\n]+?)["']?\s*$/m)||[])[1]||repo.description||"";
    state={url:"https://github.com/"+u.owner+"/"+u.repo+(u.path?"/tree/"+ref+"/"+u.path:""),name:name.trim(),desc:desc.trim(),stars:repo.stargazers_count||0,
      license:(repo.license&&repo.license.spdx_id)||"",skills:skills.length,errors:errs,listed:!!hit,path:main};
    $("sub-card").innerHTML='<div class="sub-card"><h3>'+esc(state.name)+'</h3><div class="sub-muted">'+esc(u.owner)+' · '+state.stars.toLocaleString()+' ★'+(state.license?' · '+esc(state.license):'')+(state.skills>1?' · '+state.skills+' skills':'')+'</div><p style="margin:8px 0 0">'+esc(state.desc.slice(0,300))+'</p></div>'+
      (errs?'<p class="sub-muted" style="color:#fcd34d;margin-top:10px">Fix the errors above first if you can: skills with errors may not load in Claude Code. You can still submit.</p>':'');
    $("sub-final").style.display="block";
  }catch(e){s1&&s1.remove();
    if(e.message==="404")step("error","Repo not found","Check the link, and that the repo is public.");
    else if(e.message==="rate")step("warn","GitHub is rate-limiting checks from your network","Wait a few minutes, or <a href=\"https://github.com/"+REPO+"/issues/new?labels=submission&title="+encodeURIComponent("Add skill: "+$("sub-url").value)+"\" rel=\"noopener\">submit without the check</a>.");
    else step("error","Couldn't read the repo ("+esc(e.message)+")","Try again, or <a href=\"https://github.com/"+REPO+"/issues/new?labels=submission\" rel=\"noopener\">open an issue</a> with the link.");
  }finally{go.disabled=false}}
go.addEventListener("click",check);
$("sub-url").addEventListener("keydown",function(e){if(e.key==="Enter")check()});
$("sub-send").addEventListener("click",function(){if(!state)return;
  var body="**Repo:** "+state.url+"\n**Name:** "+state.name+"\n**Category:** "+$("sub-cat").value+"\n**Skills in repo:** "+state.skills+"\n**License:** "+(state.license||"none")+
    "\n**Stars:** "+state.stars+"\n\n**Description (from SKILL.md):**\n> "+state.desc.replace(/\n/g," ")+"\n\n**Notes from the author:**\n"+($("sub-note").value.trim()||"_none_")+
    "\n\n---\n_Checked on skillnest.dev/submit: "+(state.errors?state.errors+" validator error(s)":"no validator errors")+(state.listed?", already listed (update request)":"")+"._";
  var url="https://github.com/"+REPO+"/issues/new?labels=submission&title="+encodeURIComponent((state.listed?"Update skill: ":"Add skill: ")+state.name)+"&body="+encodeURIComponent(body);
  window.open(url,"_blank","noopener");
  if(window.gtag)gtag("event","submit_skill",{skill:state.name});});
var q=new URLSearchParams(location.search).get("url");if(q){$("sub-url").value=q;check()}
})();
"""


def render(layout, site_name: str) -> str:
    cats = "".join(f'<option value="{c}">{c.replace("-", " ").title()}</option>' for c in CATEGORIES)
    body = (CSS + HTML.replace("__CATS__", cats).replace("__REPO__", REPO)
            + "<script>" + VALIDATE_JS + "</script><script>" + UI_JS.replace("__REPO__", REPO) + "</script>")
    howto = {"@context": "https://schema.org", "@type": "HowTo", "name": "Submit a Claude Code skill to SkillNest",
             "step": [{"@type": "HowToStep", "text": "Paste the GitHub URL of your skill repo or folder."},
                      {"@type": "HowToStep", "text": "Review the automatic check of your SKILL.md, license and scripts."},
                      {"@type": "HowToStep", "text": "Pick a category and submit the pre-filled GitHub issue."}]}
    return layout(
        title=f"Submit a Claude Code Skill (Free Listing + Instant Check) — {site_name}",
        description="Get your Claude Code skill listed on SkillNest for free. Paste your GitHub link for an instant SKILL.md check, then submit in one click.",
        body=body,
        canonical="/submit/",
        extra_head=f'<script type="application/ld+json">{json.dumps(howto)}</script>',
    )
