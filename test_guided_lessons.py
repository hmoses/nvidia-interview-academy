"""Verify actual Python REPL commands, unchanged workshop files, and HTML/README parity."""
from pathlib import Path
import html
import re
import subprocess
import sys
import tempfile
from build_guided_lessons import read_files,code_lines,ROOT,START,END

def plain(s):
    return html.unescape(re.sub(r'<[^>]+>','',s))

def main():
    page=(ROOT/'index.html').read_text(); files=read_files(); readme=files['README.md']; examples=sorted(k for k in files if k.startswith('examples/') and k.endswith('.py'))
    guides=re.findall(re.escape(START)+r'(.*?)'+re.escape(END),page,re.S)
    md=re.findall(re.escape(START)+r'(.*?)'+re.escape(END),readme,re.S)
    assert len(guides)==len(md)==len(examples)==25
    for i,(section,doc,path) in enumerate(zip(guides,md,examples)):
        assert '<details class="guided-vs" open>' in section
        assert 'collapse for independent challenge' in section
        commands=[plain(x) for x in re.findall(r'<pre class="shell-commands">(.*?)</pre>',section,re.S)]
        expected=plain(re.search(r'<pre class="guided-output">(.*?)</pre>',section,re.S).group(1)); lines=code_lines(files[path],i)
        assert commands==['source .venv/bin/activate','python','\n'.join(lines),'exit()','python '+path],(i,commands)
        assert all(line in doc for line in lines) and 'python '+path in doc and expected in doc
        # Actual interactive Python input, with an explicit fresh session and exit.
        result=subprocess.run([sys.executable,'-q','-i'],input='\n'.join(lines)+'\nexit()\n',text=True,capture_output=True,check=True)
        assert result.stdout.strip()==expected,(i,result.stdout,expected)
        assert 'Traceback' not in result.stderr,(i,result.stderr)
        # Existing browser starter and Reveal button remain separate.
        assert f'id="e{i}"' in page and f'onclick="reveal({i})"' in page
    assert code_lines(files[examples[2]],2)==["apis = {'init', 'run', 'close'}", "documented = {'init', 'run'}", 'print(sorted(apis - documented))']
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([sys.executable,str(ROOT/'setup_workshop.py')],cwd=t,check=True,capture_output=True)
        lab=Path(t)/'nvidia-docs-lab'; assert (lab/'README.md').read_text()==readme
        subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=lab,check=True)
    print('PASS: all 25 guided sequences ran in fresh actual Python REPLs; expected output, copy-only commands, downloadable README and 25 untouched examples verified.')
if __name__=='__main__':main()
