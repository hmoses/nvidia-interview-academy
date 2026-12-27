"""Generate the visible, copy-safe guided VS Code steps from the existing examples.

Run from any directory: python3 build_guided_lessons.py. No dependencies.
"""
from pathlib import Path
import ast
import html
import io
import keyword
import re
import tokenize

ROOT = Path(__file__).resolve().parent
START = '<!-- GUIDED_VS_START -->'
END = '<!-- GUIDED_VS_END -->'
CSS = '''/* Guided VS Code steps: visibly separate shell, Python and expected output. */
.guided-vs{background:#14201e;border:1px solid #4b7188;border-radius:12px;padding:14px;margin:18px 0}.guided-vs>summary{color:#d5f4b5}.guided-vs ol{padding-inline-start:1.4em}.guided-vs li{margin:14px 0}.guided-vs .shell-example{margin:8px 0 14px}.guided-vs [data-context="repl"]{border-color:#4b7188}.guided-vs .guided-output{background:#0c131a;border:1px solid #40513d;border-radius:8px;padding:12px;color:#f4e9ac}.guided-vs .py-string{color:#b5e6a2}.guided-vs .py-number{color:#ffd28a}.guided-vs .py-keyword{color:#e8b8ff}.guided-vs .py-builtin{color:#aee8ff}.guided-vs .py-op{color:#e4d9a8}.guided-vs .py-comment{color:#a8d98c}.guided-vs .shell-commands{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}.guided-vs .shell-copy{min-height:36px}'''

def read_files():
    tree = ast.parse((ROOT / 'setup_workshop.py').read_text())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FILES' for t in n.targets))

def code_lines(source, index):
    lines = [line for line in source.splitlines() if line.strip() and not line.lstrip().startswith('#')]
    if index == 2:
        # The learner's specific example uses conventional spacing; semantics unchanged.
        lines = ["apis = {'init', 'run', 'close'}", "documented = {'init', 'run'}", 'print(sorted(apis - documented))']
    return lines

def highlight(line):
    pieces=[]; end=0
    for t in tokenize.generate_tokens(io.StringIO(line+'\n').readline):
        if t.type in (tokenize.ENDMARKER,tokenize.NEWLINE,tokenize.NL): continue
        a,b=t.start[1], t.end[1]
        pieces.append(html.escape(line[end:a])); value=html.escape(t.string)
        cls = {tokenize.STRING:'py-string',tokenize.NUMBER:'py-number',tokenize.OP:'py-op',tokenize.COMMENT:'py-comment'}.get(t.type)
        if t.type==tokenize.NAME:
            cls='py-keyword' if keyword.iskeyword(t.string) else ('py-builtin' if t.string in {'print','sorted','set','all','sum','len','exit'} else None)
        pieces.append(f'<span class="{cls}">{value}</span>' if cls else value); end=b
    return ''.join(pieces)+html.escape(line[end:])

def block(lines, context):
    name='Copy Python statements only' if context=='repl' else 'Copy shell command only'
    inner='\n'.join(f'<span class="shell-command">{highlight(line) if context=="repl" else html.escape(line)}</span>' for line in lines)
    return f'<div class="shell-example" data-context="{context}"><button type="button" class="shell-copy">{name}</button><pre class="shell-commands">{inner}</pre><span class="shell-feedback" role="status" aria-live="polite"></span></div>'

def lesson(index, path, lines, expected):
    code=block(lines,'repl'); extra=' <strong>After typing <code>documented</code>, the next line is <code>print(sorted(apis - documented))</code>.</strong>' if index==2 else ''
    return f'''{START}<details class="guided-vs" open><summary>Guided VS Code walkthrough — exact lines (collapse for independent challenge)</summary><p><strong>Work in your Mac's VS Code Terminal, not the browser editor.</strong> Open the <code>nvidia-docs-lab</code> folder and select its <code>.venv</code> interpreter. The zsh shell prompt ends in <code>%</code>; Python's prompt is <code>&gt;&gt;&gt;</code>. Never type the prompt markers themselves.</p><ol><li><strong>At the shell (<code>%</code>):</strong> if you are already at <code>&gt;&gt;&gt;</code>, type <code>exit()</code> first. If the existing virtual environment is not active, run this shell command:{block(['source .venv/bin/activate'],'shell')}Then start a fresh interactive Python session:{block(['python'],'shell')}Wait until <code>&gt;&gt;&gt;</code> appears.</li><li><strong>At Python (<code>&gt;&gt;&gt;</code>):</strong> type each line below in order, pressing Return after each complete line. The assignments are silent; the final print displays the answer.{extra}{code}</li><li><strong>Expected Python output (do not type this):</strong><pre class="guided-output">{html.escape(expected)}</pre></li><li><strong>Return to the shell:</strong> at <code>&gt;&gt;&gt;</code> enter:{block(['exit()'],'repl')}Wait for the zsh <code>%</code> prompt again.</li><li><strong>At the shell (<code>%</code>):</strong> run the saved, annotated example from the project root:{block(['python '+path],'shell')}It should print the same result and return to the shell. Open <code>{path}</code> in the VS Code editor to inspect the comments; do not paste shell commands into a Python file.</li></ol><p><strong>Try independently instead:</strong> collapse this walkthrough and use the starter editor below. Run Python, compare your result with Reveal solution, then change one input and predict the new result.</p></details>{END}'''

def readme_steps(path,lines,expected):
    return f'''<!-- GUIDED_VS_START -->
**Guided VS Code walkthrough (macOS)**

1. At the zsh shell prompt `%`, activate the existing `.venv` if needed: `source .venv/bin/activate`. If you are at `>>>`, type `exit()` first. From the project root, start Python:

   ```sh
   python
   ```

2. Wait for `>>>`. Type each complete Python line below in order, pressing Return after each. Never type the prompt marker. Assignments are silent; the print displays the answer.

   ```python
'''+''.join('   '+line+'\n' for line in lines)+f'''   ```

3. Expected output (do not type):

   ```text
   {expected}
   ```

4. At `>>>`, type `exit()` and wait for the zsh `%` prompt. Run the annotated file from the project root:

   ```sh
   python {path}
   ```

   It prints the same answer and returns to the shell. Open the file to inspect the comments; for independent practice, write the transformation before viewing the worked example.
<!-- GUIDED_VS_END -->

'''

def main():
    files=read_files(); page=ROOT/'index.html'; s=page.read_text(); s=re.sub(re.escape(START)+r'.*?'+re.escape(END),'',s,flags=re.S)
    if CSS not in s: s=s.replace('</style>',CSS+'</style>',1)
    readme=files['README.md']; readme=re.sub(re.escape(START)+r'.*?'+re.escape(END)+r'\n\n','',readme,flags=re.S)
    examples=sorted(k for k in files if k.startswith('examples/') and k.endswith('.py')); assert len(examples)==25
    for i,path in enumerate(examples):
        target=f'<textarea aria-label="Python editor" id="e{i}">'; assert s.count(target)==1
        start=s.index(f'<details id="m{i}">'); end=s.find(f'<details id="m{i+1}">',start) if i<24 else s.index('<script',start); section=s[start:end]
        expected=html.unescape(re.search(r'<p><strong>Expected output:</strong></p><pre>(.*?)</pre>',section,re.S).group(1))
        lines=code_lines(files[path],i); s=s.replace(target,lesson(i,path,lines,expected)+target,1)
        anchor=f'Run: `python {path}`\n\nExpected: '; begin=readme.index(anchor); insert_at=readme.index('\n\n',begin+len(anchor))+2
        readme=readme[:insert_at]+readme_steps(path,lines,expected)+readme[insert_at:]
    page.write_text(s)
    setup=ROOT/'setup_workshop.py'; txt=setup.read_text(); txt,n=re.subn(r"(?m)^    'README\.md': .*,$",lambda _:"    'README.md': "+repr(readme)+',',txt); assert n==1; setup.write_text(txt)
    print('Generated 25 visible guided lessons and downloadable README sections.')

if __name__=='__main__': main()
