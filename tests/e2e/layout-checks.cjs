const widths = [280, 320, 360, 390, 480, 481, 600, 601, 760, 761, 768, 900, 901, 1024, 1280, 1366, 1440, 1920];
const sizes = [[320,568],[360,640],[375,667],[390,844],[393,852],[412,915],[414,896],[430,932],[480,800],[640,360],[768,1024],[800,1280],[820,1180],[1024,768],[1280,720],[1366,768],[1440,900],[1536,864],[1600,900],[1920,1080],[2560,1440],[1280,1024],[2002,1222],[3440,1440],[3840,2160],[844,500],[844,501],[1366,500],[1366,501]];
const viewports = [...new Map([...widths.map(width=>({width,height:900})),...sizes.map(([width,height])=>({width,height}))].map(size=>[`${size.width}x${size.height}`,size])).values()];
const core = [{width:280,height:653},{width:390,height:844},{width:768,height:1024},{width:1366,height:900}];
async function measure(page, name, results, dimensions=core) {
    const previous=page.viewportSize();
    for(const size of dimensions) {
        await page.setViewportSize(size);await page.evaluate(()=>document.fonts.ready);
        const findings=await page.evaluate(()=>{
            const visible=e=>e.checkVisibility()&&e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0;
            const issues=[];
            if(document.documentElement.scrollWidth>innerWidth+1)issues.push('document overflow');
            for(const e of document.querySelectorAll('button,.button-link,.account-action,.option,.prerequisite,.game-sidebar a,.brand,summary,input:not([type=hidden]):not([type=checkbox]):not([type=radio]),select,textarea')) {
                if(!visible(e))continue;const r=e.getBoundingClientRect();const label=(e.getAttribute('aria-label')||e.textContent||e.id).trim().slice(0,65);
                if(r.width<43||r.height<43)issues.push('small target: '+label);
                if(r.left < -1||r.right>innerWidth+1)issues.push('outside viewport: '+label);
                if(!['SELECT','INPUT','TEXTAREA'].includes(e.tagName)&&e.scrollWidth>e.clientWidth+2)issues.push('clipped: '+label);
            }
            for(const e of document.querySelectorAll('dialog header,article header,section header,.work header,dialog footer,article footer,section footer')) {
                if(!visible(e))continue;const s=getComputedStyle(e);
                if(parseFloat(s.paddingLeft)+parseFloat(s.paddingRight)>=20)issues.push('nested header padding leak: '+e.className);
            }
            for(const e of document.querySelectorAll('button.primary:disabled')) {
                if(!visible(e))continue;
                if(getComputedStyle(e).borderTopStyle!=='dashed')issues.push('primary disabled style overridden: '+e.textContent.trim().slice(0,30));
            }
            for(const e of document.querySelectorAll('.starter-modal-close,.badge,.exercise-status-badge,.exercise-kind-badge,.course-state-pill,.priority-rank,.mock-timer-badge,.study-limit-badge,.tutor-copy-btn,.tutor-code-copy-btn')) {
                if(!visible(e))continue;
                const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let n;
                while((n=w.nextNode())) {
                    const v=n.nodeValue||'',re=/\S+/g;let m;
                    while((m=re.exec(v))) {
                        if(m[0].length<2)continue;const rg=document.createRange();rg.setStart(n,m.index);rg.setEnd(n,m.index+m[0].length);
                        const ys=[];for(const rr of [...rg.getClientRects()].filter(x=>x.width>0.5&&x.height>0.5))if(!ys.some(y=>Math.abs(y-rr.top)<4))ys.push(rr.top);
                        if(ys.length>1)issues.push('mid-word wrap: '+m[0]+' in '+e.textContent.trim().slice(0,30));
                    }
                }
            }
            const openDlg=document.querySelector('dialog[open]');
            if(openDlg&&openDlg.id==='tutor-chat-panel') {
                const dr=openDlg.getBoundingClientRect(), dlgOverflowY=getComputedStyle(openDlg).overflowY;
                if(dlgOverflowY!=='auto') {
                    for(const sel of ['.tutor-actions','.tutor-compose']) {
                        const el=openDlg.querySelector(sel);
                        if(el&&visible(el)&&el.getBoundingClientRect().bottom>dr.bottom+1)issues.push('dialog bottom clip: '+sel);
                    }
                }
                const tr=openDlg.querySelector('.tutor-transcript');
                if(tr&&visible(tr)&&tr.getBoundingClientRect().height<40)issues.push('tutor transcript crushed: '+Math.round(tr.getBoundingClientRect().height)+'px');
            }
            if(openDlg) {
                const sm=openDlg.querySelector('.starter-modal');
                if(sm&&visible(sm)&&getComputedStyle(sm).overflowY!=='auto') {
                    const body=sm.querySelector(':scope > .starter-modal-body');
                    if(body&&visible(body)) {
                        const br=body.getBoundingClientRect(), sr=sm.getBoundingClientRect();
                        const visH=Math.min(br.bottom,sr.bottom)-Math.max(br.top,sr.top);
                        if(visH<120)issues.push('starter modal body crushed: '+Math.round(visH)+'px');
                    }
                }
            }
            for(const c of (openDlg||document).querySelectorAll('.paper-surface .inline-code, .paper-surface code')) {
                if(!visible(c)||c.closest('pre'))continue;
                if(getComputedStyle(c).backgroundColor==='rgb(16, 21, 18)')issues.push('dark inline-code on paper-surface: '+c.textContent.trim().slice(0,30));
            }
            if(innerWidth>=1024) {
                for(const h of (openDlg||document).querySelectorAll('.study-day-heading')) {
                    if(!visible(h))continue;const tb=h.querySelector(':scope > .toolbar');if(!tb||!visible(tb))continue;
                    const btns=[...tb.querySelectorAll('button,a.button-link')].filter(visible);
                    if(btns.length>=2&&btns.length<=3) {
                        const ys=[...new Set(btns.map(b=>Math.round(b.getBoundingClientRect().top/6)*6))];
                        if(ys.length>1)issues.push('heading toolbar wrapped: '+btns.map(b=>b.textContent.trim().slice(0,18)).join(' | '));
                    }
                }
            }
            for(const pre of (openDlg||document).querySelectorAll('pre')) {
                if(!visible(pre))continue;
                if(pre.scrollWidth>pre.clientWidth+2&&!pre.hasAttribute('tabindex'))issues.push('scrollable pre missing tabindex');
            }
            for(const b of (openDlg||document).querySelectorAll('.badge.is-done,.badge.is-weak')) {
                if(!visible(b))continue;const s=getComputedStyle(b);
                if(s.backgroundColor==='rgb(39, 47, 41)'&&s.color==='rgb(245, 243, 233)')issues.push('dead badge class: '+b.textContent.trim().slice(0,30));
            }
            for(const tb of (openDlg||document).querySelectorAll('.toolbar')) {
                if(!visible(tb))continue;const prev=tb.previousElementSibling;
                if(prev&&visible(prev)&&prev.matches('.study-fields,.practical-lab,.chapter-briefing,.interview-simulator,.study-budget')) {
                    if(tb.getBoundingClientRect().top-prev.getBoundingClientRect().bottom<4)issues.push('zero vertical gap before toolbar');
                }
            }
            for(const button of document.querySelectorAll('button + button')) {
                const previous=button.previousElementSibling;if(!visible(button)||!visible(previous))continue;
                const a=previous.getBoundingClientRect(),b=button.getBoundingClientRect();
                if(Math.abs(a.top-b.top)<2&&Math.min(Math.abs(a.right-b.left),Math.abs(b.right-a.left))<7)issues.push('adjacent buttons without gap: '+button.textContent.trim().slice(0,30));
            }
            const clippedRect = e => {
                const box = e.getBoundingClientRect();
                const r = {left:box.left,right:box.right,top:box.top,bottom:box.bottom};
                for(let parent=e.parentElement;parent;parent=parent.parentElement) {
                    const style=getComputedStyle(parent),p=parent.getBoundingClientRect();
                    if(/auto|scroll|hidden|clip/.test(style.overflowX)){r.left=Math.max(r.left,p.left);r.right=Math.min(r.right,p.right);}
                    if(/auto|scroll|hidden|clip/.test(style.overflowY)){r.top=Math.max(r.top,p.top);r.bottom=Math.min(r.bottom,p.bottom);}
                }
                return r;
            };
            const blocks=[...(document.querySelector('dialog[open]')||document).querySelectorAll('button,select,input:not([type=hidden]),textarea,h1,h2,h3,h4,p,label,pre,summary,th')].filter(visible).map(e=>({e,r:clippedRect(e)})).filter(({r})=>r.right>r.left&&r.bottom>r.top);
            for(let i=0;i<blocks.length;i++)for(let j=i+1;j<blocks.length;j++) {
                const a=blocks[i],b=blocks[j];if(a.e.contains(b.e)||b.e.contains(a.e))continue;
                if(Math.min(a.r.right,b.r.right)-Math.max(a.r.left,b.r.left)>1&&Math.min(a.r.bottom,b.r.bottom)-Math.max(a.r.top,b.r.top)>1)issues.push('overlap: '+a.e.tagName+'/'+b.e.tagName+' '+a.e.textContent.trim().slice(0,30));
            }
            return [...new Set(issues)];
        });
        results.push({name,...size,findings});
    }
    await page.setViewportSize(previous);
}
async function enlarged(page,name,results) {
    await page.evaluate(()=>document.documentElement.style.fontSize='200%');
    await measure(page,name+' text 200%',results,[{width:320,height:568},{width:768,height:1024},{width:1366,height:900}]);
    await page.evaluate(()=>document.documentElement.style.fontSize='');
}
module.exports={viewports,core,measure,enlarged};
