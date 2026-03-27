import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="図形分割パズル Pro Max Magnet", layout="wide")
st.title("✂️ 図形パズル（マグネット機能・UI刷新版）")

canvas_code = f"""
<div id="ui" style="margin-bottom: 10px; font-family: sans-serif; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; background: #f9f9f9; padding: 10px; border-radius: 10px; border: 1px solid #ddd;">
    <div id="shape-creator">
        <button onclick="closeShape()" id="btn-close" style="padding: 12px 18px; background: #32CD32; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold;">📏 かんせい</button>
    </div>
    <div id="action-modes" style="display: none; gap: 8px;">
        <button onclick="setMode('move')" id="btn-move" style="padding: 10px 15px; background: #4169E1; color: white; border: none; border-radius: 8px; cursor: pointer;">🖐️ いどう</button>
        <button onclick="setMode('cut')" id="btn-cut" style="padding: 10px 15px; background: #f0f0f0; color: #333; border: 2px solid #ccc; border-radius: 8px; cursor: pointer;">✂️ きる</button>
        <button onclick="setMode('camera')" id="btn-camera" style="padding: 10px 15px; background: #f0f0f0; color: #333; border: 2px solid #ccc; border-radius: 8px; cursor: pointer;">🖼️ はいけい</button>
    </div>
    <div style="display: flex; gap: 5px; background: #fff; padding: 5px; border: 1px solid #ccc; border-radius: 8px;">
        <button onclick="adjustZoom(1.2)" style="padding: 8px 12px; cursor: pointer; border: none; background: #eef; border-radius: 4px; font-weight: bold;">➕ かくだい</button>
        <button onclick="adjustZoom(0.8)" style="padding: 8px 12px; cursor: pointer; border: none; background: #eee; border-radius: 4px; font-weight: bold;">➖ しゅくしょう</button>
    </div>
    <div style="display: flex; align-items: center; gap: 5px; background: #fff; padding: 5px 10px; border: 1px solid #ccc; border-radius: 8px;">
        <input type="checkbox" id="magnet-toggle" checked style="width: 18px; height: 18px; cursor: pointer;">
        <label for="magnet-toggle" style="font-weight: bold; cursor: pointer; user-select: none;">🧲 ピタッ（吸着）</label>
    </div>
    <button onclick="undo()" style="padding: 10px 15px; background: #fdfd96; color: #333; border: 1px solid #cc0; border-radius: 8px; cursor: pointer; font-weight: bold;">↩️ もどる</button>
    <button onclick="resetCanvas()" style="padding: 10px 15px; background: #ffeded; color: #d00; border: 1px solid #fcc; border-radius: 8px; cursor: pointer; font-weight: bold;">🧹 リセット</button>
    
    <div style="margin-left: 10px; font-size: 0.9em; color: #666; display: flex; gap: 10px; align-items: center; border-left: 2px solid #ddd; padding-left: 15px;">
        <span>🔄：まわす</span>
        <span>💎：はんてん</span>
    </div>
</div>

<canvas id="c" width="1000" height="600" style="background: white; border: 2px solid #90EE90; border-radius: 8px; touch-action: none;"></canvas>

<script>
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');

let rawPts = [];
let closed = false;
let shapes = [];
let currentMode = 'move';
let isDragging = false;
let dragShape = null;
let splitStart = null;
let currentMouse = null;
let lastMouse = {{x:0, y:0}};

let scale = 1.0;
let offsetX = 0;
let offsetY = 0;
const baseSpacing = 50;

let history = [];
function saveHistory() {{
    history.push(JSON.stringify({{ closed, rawPts, shapes, scale, offsetX, offsetY }}));
    if (history.length > 30) history.shift();
}}

function undo() {{
    if (history.length === 0) return;
    const last = JSON.parse(history.pop());
    closed = last.closed; rawPts = last.rawPts; shapes = last.shapes;
    scale = last.scale; offsetX = last.offsetX; offsetY = last.offsetY;
    document.getElementById('shape-creator').style.display = closed ? 'none' : 'block';
    document.getElementById('action-modes').style.display = closed ? 'flex' : 'none';
    draw();
}}

function getPos(e) {{
    const rect = canvas.getBoundingClientRect();
    const cx = e.touches ? e.touches[0].clientX : e.clientX;
    const cy = e.touches ? e.touches[0].clientY : e.clientY;
    const x = cx - rect.left;
    const y = cy - rect.top;
    const worldX = (x - offsetX) / scale;
    const worldY = (y - offsetY) / scale;
    return {{ 
        x: worldX, 
        y: worldY, 
        gx: Math.round(worldX / baseSpacing), 
        gy: Math.round(worldY / baseSpacing), 
        screenX: x, 
        screenY: y 
    }};
}}

function adjustZoom(factor) {{
    saveHistory();
    const oldScale = scale;
    scale *= factor;
    offsetX = (canvas.width / 2) - (canvas.width / 2 - offsetX) * (scale / oldScale);
    offsetY = (canvas.height / 2) - (canvas.height / 2 - offsetY) * (scale / oldScale);
    draw();
}}

function setMode(mode) {{
    currentMode = mode;
    ['move', 'cut', 'camera'].forEach(m => {{
        const btn = document.getElementById('btn-' + m);
        btn.style.background = (m === mode) ? (m === 'cut' ? '#FF4B4B' : '#4169E1') : '#f0f0f0';
        btn.style.color = (m === mode) ? 'white' : '#333';
    }});
}}

function isPointInPoly(pt, sh) {{
    let inside = false;
    const px = pt.x / baseSpacing;
    const py = pt.y / baseSpacing;
    for (let i = 0, j = sh.length - 1; i < sh.length; j = i++) {{
        let xi = sh[i].x, yi = sh[i].y, xj = sh[j].x, yj = sh[j].y;
        if (((yi > py) != (yj > py)) && (px < (xj - xi) * (py - yi) / (yj - yi) + xi)) inside = !inside;
    }}
    return inside;
}}

function draw() {{
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.save();
    ctx.translate(offsetX, offsetY);
    ctx.scale(scale, scale);

    const s = baseSpacing;
    const left = -offsetX / scale;
    const top = -offsetY / scale;
    const right = (canvas.width - offsetX) / scale;
    const bottom = (canvas.height - offsetY) / scale;

    ctx.strokeStyle = '#f0fdf0'; ctx.lineWidth = 1/scale;
    for(let x = Math.floor(left/s)*s; x <= right; x += s) {{ ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bottom); ctx.stroke(); }}
    for(let y = Math.floor(top/s)*s; y <= bottom; y += s) {{ ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(right, y); ctx.stroke(); }}
    
    ctx.fillStyle = '#90EE90';
    for(let x = Math.floor(left/s)*s; x <= right; x += s)
        for(let y = Math.floor(top/s)*s; y <= bottom; y += s)
            {{ ctx.beginPath(); ctx.arc(x, y, 2/scale, 0, Math.PI*2); ctx.fill(); }}

    if (!closed && rawPts.length > 0) {{
        ctx.strokeStyle = 'RoyalBlue'; ctx.lineWidth = 4/scale;
        ctx.beginPath(); ctx.moveTo(rawPts[0].x*s, rawPts[0].y*s);
        rawPts.forEach(p => ctx.lineTo(p.x*s, p.y*s));
        ctx.stroke();
        rawPts.forEach(p => {{
            ctx.fillStyle = 'RoyalBlue'; ctx.beginPath(); ctx.arc(p.x*s, p.y*s, 8/scale, 0, Math.PI*2); ctx.fill();
            ctx.strokeStyle = 'white'; ctx.lineWidth = 2/scale; ctx.stroke();
        }});
    }}

    shapes.forEach((shape, idx) => {{
        ctx.fillStyle = `hsla(${{idx * 137.5}}, 70%, 60%, 0.4)`;
        ctx.strokeStyle = 'RoyalBlue'; ctx.lineWidth = 3/scale;
        ctx.beginPath(); ctx.moveTo(shape[0].x*s, shape[0].y*s);
        shape.forEach(p => ctx.lineTo(p.x*s, p.y*s));
        ctx.closePath(); ctx.fill(); ctx.stroke();

        let cx = shape.reduce((sum,p)=>sum+p.x,0)/shape.length * s;
        let cy = shape.reduce((sum,p)=>sum+p.y,0)/shape.length * s;
        ctx.save(); ctx.setTransform(1,0,0,1,0,0);
        let screenBtnX = cx * scale + offsetX;
        let screenBtnY = cy * scale + offsetY;
        ctx.fillStyle = 'white'; ctx.strokeStyle = '#666'; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.arc(screenBtnX-25, screenBtnY, 20, 0, Math.PI*2); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.arc(screenBtnX+25, screenBtnY, 20, 0, Math.PI*2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = 'black'; ctx.font = '22px serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText('🔄', screenBtnX-25, screenBtnY); ctx.fillText('💎', screenBtnX+25, screenBtnY);
        ctx.restore();
    }});

    if (currentMode === 'cut' && splitStart && currentMouse) {{
        ctx.setLineDash([5, 5]); ctx.strokeStyle = '#FF4B4B'; ctx.lineWidth = 4/scale;
        let targetX = currentMouse.x, targetY = currentMouse.y;
        if(document.getElementById('magnet-toggle').checked) {{
            targetX = Math.round(targetX/s)*s; targetY = Math.round(targetY/s)*s;
        }}
        ctx.beginPath(); ctx.moveTo(splitStart.gx*s, splitStart.gy*s);
        ctx.lineTo(targetX, targetY); ctx.stroke();
    }}
    ctx.restore();
}}

function handleStart(e) {{
    const pos = getPos(e);
    if (!closed) {{ saveHistory(); rawPts.push({{x: pos.gx, y: pos.gy}}); }}
    else {{
        for (let i = shapes.length - 1; i >= 0; i--) {{
            let s = baseSpacing;
            let cx = shapes[i].reduce((sum,p)=>sum+p.x,0)/shapes[i].length * s * scale + offsetX;
            let cy = shapes[i].reduce((sum,p)=>sum+p.y,0)/shapes[i].length * s * scale + offsetY;
            if(Math.hypot(pos.screenX - (cx - 25), pos.screenY - cy) < 20) {{ saveHistory(); rotateShape(shapes[i]); draw(); return; }}
            if(Math.hypot(pos.screenX - (cx + 25), pos.screenY - cy) < 20) {{ saveHistory(); flipShape(shapes[i]); draw(); return; }}
        }}
        if (currentMode === 'move') {{
            let targetIdx = -1;
            for (let i = shapes.length - 1; i >= 0; i--) {{
                if (isPointInPoly(pos, shapes[i])) {{ targetIdx = i; break; }}
            }}
            if (targetIdx !== -1) {{
                saveHistory();
                isDragging = true;
                dragShape = shapes[targetIdx];
                shapes.push(shapes.splice(targetIdx, 1)[0]);
                lastMouse = pos;
            }}
        }} else if (currentMode === 'cut') {{ saveHistory(); splitStart = pos; }}
        else if (currentMode === 'camera') {{ isDragging = true; lastMouse = pos; }}
    }}
    draw();
}}

function handleMove(e) {{
    const pos = getPos(e);
    if (isDragging) {{
        if (currentMode === 'move' && dragShape) {{
            let dx = (pos.x - lastMouse.x) / baseSpacing;
            let dy = (pos.y - lastMouse.y) / baseSpacing;
            dragShape.forEach(p => {{ p.x += dx; p.y += dy; }});
        }} else if (currentMode === 'camera') {{
            offsetX += (pos.screenX - lastMouse.screenX);
            offsetY += (pos.screenY - lastMouse.screenY);
        }}
        lastMouse = pos;
    }} else if (splitStart) {{ currentMouse = pos; }}
    draw();
    if(e.cancelable) e.preventDefault();
}}

function handleEnd() {{
    if (currentMode === 'cut' && splitStart && currentMouse) {{
        let endPos = currentMouse;
        if(document.getElementById('magnet-toggle').checked) {{
            endPos = {{ gx: Math.round(currentMouse.x/baseSpacing), gy: Math.round(currentMouse.y/baseSpacing) }};
        }}
        splitShape(splitStart, endPos);
    }}
    if (isDragging && dragShape && document.getElementById('magnet-toggle').checked && currentMode === 'move') {{
        let avgDX = 0, avgDY = 0;
        dragShape.forEach(p => {{
            avgDX += (Math.round(p.x) - p.x);
            avgDY += (Math.round(p.y) - p.y);
        }});
        avgDX /= dragShape.length; avgDY /= dragShape.length;
        if(Math.abs(avgDX) < 0.3 && Math.abs(avgDY) < 0.3) {{
            dragShape.forEach(p => {{ p.x = Math.round(p.x); p.y = Math.round(p.y); }});
        }}
    }}
    isDragging = false; dragShape = null; splitStart = null; currentMouse = null;
    draw();
}}

function rotateShape(t) {{
    let cx = t.reduce((s,p)=>s+p.x,0)/t.length, cy = t.reduce((s,p)=>s+p.y,0)/t.length;
    t.forEach(p => {{ let tx = p.x-cx, ty = p.y-cy; p.x = cx-ty; p.y = cy+tx; }});
    if(document.getElementById('magnet-toggle').checked) {{
        t.forEach(p => {{ p.x = Math.round(p.x); p.y = Math.round(p.y); }});
    }}
}}

function flipShape(t) {{
    let cx = t.reduce((s,p)=>s+p.x,0)/t.length;
    t.forEach(p => {{ let tx = p.x-cx; p.x = cx-tx; }});
    if(document.getElementById('magnet-toggle').checked) {{
        t.forEach(p => {{ p.x = Math.round(p.x); p.y = Math.round(p.y); }});
    }}
}}

function splitShape(sPt, ePt) {{
    let next = []; let changed = false;
    shapes.forEach(sh => {{
        let newP = []; let hasI = false;
        for (let i=0; i<sh.length; i++) {{
            let p1=sh[i], p2=sh[(i+1)%sh.length];
            newP.push({{x: p1.x, y: p1.y}});
            let a1=ePt.gy-sPt.gy, b1=sPt.gx-ePt.gx, c1=a1*sPt.gx+b1*sPt.gy;
            let a2=p2.y-p1.y, b2=p1.x-p2.x, c2=a2*p1.x+b2*p1.y, det=a1*b2-a2*b1;
            if (Math.abs(det)>0.0001) {{
                let x=(b2*c1-b1*c2)/det, y=(a1*c2-a2*c1)/det;
                if (x>=Math.min(p1.x,p2.x)-0.001 && x<=Math.max(p1.x,p2.x)+0.001 && y>=Math.min(p1.y,p2.y)-0.001 && y<=Math.max(p1.y,p2.y)+0.001) {{
                    newP.push({{x, y}}); hasI=true;
                }}
            }}
        }}
        if (hasI) {{
            let sA=[], sB=[];
            newP.forEach(p => {{
                let v = (ePt.gx-sPt.gx)*(p.y-sPt.gy) - (ePt.gy-sPt.gy)*(p.x-sPt.gx);
                if(v > 0.001) sA.push({{x: p.x, y: p.y}});
                else if(v < -0.001) sB.push({{x: p.x, y: p.y}});
                else {{ sA.push({{x: p.x, y: p.y}}); sB.push({{x: p.x, y: p.y}}); }}
            }});
            if(sA.length>=3 && sB.length>=3) {{ next.push(sA, sB); changed = true; }}
            else next.push(sh);
        }} else next.push(sh);
    }});
    if(changed) shapes = next;
}}

function closeShape() {{ if(rawPts.length<3)return; saveHistory(); closed=true; shapes.push([...rawPts]); rawPts=[]; document.getElementById('shape-creator').style.display='none'; document.getElementById('action-modes').style.display='flex'; setMode('move'); draw(); }}
function resetCanvas() {{ saveHistory(); rawPts=[]; closed=false; shapes=[]; offsetX=0; offsetY=0; scale=1.0; document.getElementById('shape-creator').style.display='block'; document.getElementById('action-modes').style.display='none'; draw(); }}

canvas.addEventListener('mousedown', handleStart);
canvas.addEventListener('mousemove', handleMove);
window.addEventListener('mouseup', handleEnd);
canvas.addEventListener('touchstart', handleStart, {{passive:false}});
canvas.addEventListener('touchmove', handleMove, {{passive:false}});
window.addEventListener('touchend', handleEnd);
window.onload = draw;
</script>
"""

components.html(canvas_code, height=760)

st.markdown("""
### 📢 修正ポイント
- **「🧹 リセット」**: アイコンはそのまま、名前をリセットに変更しました。
- **「➕ かくだい」「➖ しゅくしょう」**: 算数の用語として馴染みのある言葉を添えました。
- **「🖼️ はいけい」**: 画面全体を動かしたいときに直感的に選べる名称です。
- **「🧲 ピタッ（吸着）」**: 正確な形づくりをサポートします。
""")