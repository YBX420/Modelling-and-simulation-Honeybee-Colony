/* The story is drawn on a 360 × 202 canvas. Scroll position is the animation clock. */
(() => {
  const story = document.querySelector('.hive-story');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const stage = story.querySelector('.hive-stage');
  const beats = [...story.querySelectorAll('.hive-beat')];
  const canvases = beats.map(beat => beat.querySelector('canvas'));
  const frame = document.createElement('canvas');
  frame.width = 360;
  frame.height = 202;
  stage.append(frame);
  const subtitles = beats.map(beat => {
    const caption = document.createElement('div');
    caption.className = 'hive-caption';
    for (const line of beat.querySelectorAll('.hive-caption h2, .hive-caption p')) {
      caption.append(line.cloneNode(true));
    }
    stage.append(caption);
    return caption;
  });
  const width = 360, height = 202;
  const clamp = (n, max = 1) => Math.max(0, Math.min(max, n));
  const ease = n => n * n * (3 - 2 * n);
  const phase = (p, start, end) => ease(clamp((p - start) / (end - start)));
  const mix = (a, b, p) => a + (b - a) * p;
  const ink = '#261d27', wood = '#81452e', wax = '#f4a93f';
  const dimWax = '#b97536', lightWax = '#ffd773';
  const blue = '#81eee1', cream = '#fff1be';
  let g;
  function rect(x, y, w, h, color) {
    g.fillStyle = color;
    g.fillRect(x, y, w, h);
  }
  function poly(points, color) {
    g.fillStyle = color;
    g.beginPath();
    points.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y));
    g.closePath();
    g.fill();
  }
  function at(x, y, scale, flipped, draw) {
    g.save();
    g.translate(Math.round(x), Math.round(y));
    g.scale(flipped ? -scale : scale, scale);
    draw();
    g.restore();
  }
  function mark(x, y, color, surprise = true) {
    if (surprise) rect(x, y, 3, 8, color);
    else {
      rect(x, y, 7, 3, color);
      rect(x + 5, y + 2, 3, 4, color);
      rect(x + 2, y + 5, 4, 4, color);
    }
    rect(x + 2 * !surprise, y + 11, 3, 3, color);
  }

  // An intentionally lopsided worker, with a separate face and wings for each pose.
  function bee(x, y, size, p, {flip = false, tired = false, startle = false} = {}) {
    at(x, y, size, flip, () => {
      const wing = Math.round(5 * Math.sin(p * 61));
      rect(-14, -23 + wing, 17, 18 - wing, '#8aaeb0');
      rect(-17, -25 + wing, 13, 17 - wing, '#c4eeeb');
      rect(0, -22 - wing, 19, 18 + wing, '#9dd4d4');
      rect(3, -24 - wing, 14, 15 + wing, '#e0fbec');
      rect(-23, 7, 40, 6, ink);
      rect(-20, 12, 5, 6, '#432e34'); rect(-9, 12, 5, 7, '#432e34');
      rect(7, 12, 5, 6, '#432e34');
      rect(-28, -7, 8, 5, '#60413a');
      rect(-23, -11, 38, 23, ink);
      rect(-22, -12, 36, 7, '#ffda67');
      rect(-23, -6, 36, 15, '#ec9e35');
      rect(-19, -11, 6, 20, '#754831'); rect(-6, -11, 6, 20, '#754831');
      rect(-19, -12, 6, 4, '#ab6936'); rect(-6, -12, 6, 4, '#ab6936');
      rect(9, -12, 23, 24, ink);
      rect(9, -13, 23, 6, '#ffdb6f');
      rect(9, -8, 23, 18, '#f8ba4a');
      rect(13, -19, 3, 7, '#4d3738'); rect(10, -22, 6, 3, '#4d3738');
      rect(25, -20, 3, 8, '#4d3738'); rect(25, -23, 6, 3, '#4d3738');
      if (tired) {
        rect(13, -4, 7, 3, '#986b39'); rect(23, -3, 6, 3, '#986b39');
        rect(16, -1, 3, 4, ink); rect(25, 0, 3, 3, ink);
      } else {
        rect(14, -4, 5, startle ? 8 : 6, ink); rect(25, -4, 4, startle ? 8 : 6, ink);
        if (startle) { rect(15, -4, 2, 3, cream); rect(26, -4, 2, 3, cream); }
      }
      rect(17, 6, startle ? 6 : 5, startle ? 4 : 2, '#60413a');
      rect(27, 4, 3, 2, '#e38b4c');
    });
  }
  function mite(x, y, size, p, rattled = false) {
    at(x, y, size, false, () => {
      const foot = Math.round(2 * Math.sin(p * 70));
      for (let i = 0; i < 4; i++) {
        rect(-12 + i * 8, -8 - (i % 2 ? foot : 0), 3, 4, '#ab343f');
        rect(-12 + i * 8, 6 + (i % 2 ? foot : 0), 3, 4, '#ab343f');
      }
      rect(-15, -5, 30, 12, '#73263b');
      rect(-12, -8, 24, 14, rattled ? '#ff7959' : '#df5147');
      rect(-8, -8, 17, 2, '#ff8d62');
      rect(-6, -4, 5, 4, cream); rect(4, -4, 5, 4, cream);
      rect(rattled ? -5 : -3, -3, 2, 3, ink); rect(7, -3, 2, 3, ink);
      rect(-2, 3, 6, rattled ? 3 : 1, '#73263b');
    });
  }
  function larva(x, y, size, pupa = false) {
    at(x, y, size, false, () => {
      for (let i = 0; i < 4; i++) {
        rect(-17 + 7*i, (i+1)%3, 11, 14, '#ad784e');
        rect(-17 + 7*i, -3 + (i+1)%3, 10, 14, '#e3c290');
        rect(-16 + 7*i, -3 + (i+1)%3, 7, 4, cream);
      }
      rect(5, -9, 14, 15, '#f3d7a0');
      rect(9, -4, 5, 2, '#735144');
      if (pupa > 0) {
        const wing = Math.round(15*pupa);
        rect(5-wing, -7, wing, 9, '#c29e79');
        rect(4-wing, -8, wing, 5, cream);
        rect(3, 7, Math.round(12*pupa), 3, '#a47658');
      }
    });
  }
  function honeyShape(x, y, r, fill) {
    poly([[x-r,y-6],[x-r+4,y-6],[x-r+4,y-r*.7],[x+r-4,y-r*.7],[x+r-4,y-6],
      [x+r,y-6],[x+r,y+6],[x+r-4,y+6],[x+r-4,y+r*.7],[x-r+4,y+r*.7],[x-r+4,y+6],[x-r,y+6]],fill);
  }
  function backdrop(winter) {
    const low = winter ? '#253d4d' : '#503037';
    rect(0, 0, width, height, winter ? '#314859' : '#3c2933');
    for (let j=0; j<5; j++) for (let i=0; i<10; i++) {
      const x=23+i*39+(j%2)*19, y=12+j*32;
      honeyShape(x,y,19,low);
      honeyShape(x,y-1,15,winter ? '#2c4354' : '#412a31');
      rect(x-8,y+8,16,2,winter ? '#3a5360' : '#5d3636');
    }
    rect(0, 165, width, 37, winter ? '#372f38' : '#533637');
    rect(0, 161, width, 5, winter ? '#658183' : '#754638');
    for (let i=0; i<18; i++) rect(126+(51*i)%233, 171+(11*i)%30, 4+(7*i)%12, 2,low);
  }
  function chamber(x, y, w, h) {
    rect(x-12, y-3, w+25, h+23, wood);
    rect(x-8, y+1, w+17, h+16, dimWax);
    rect(x, y, w, h, '#5c3537');
    rect(x+9, y+6, w-18, h-14, '#492b32');
    rect(x-10, y+h-3, w+22, 9, wax);
    rect(x-7, y+h-3, w+16, 3, lightWax);
    for (let i=0; i<6; i++) rect(x-7+i*17,y+h+8+i%2*3,7,3,'#9c5831');
  }
  function cap(x, y, w) {
    rect(x-3,y-2,w+6,11,wood);
    rect(x,y-4,w,10,wax);
    rect(x+3,y-4,w-6,3,lightWax);
    for(let i=0;i<w-8;i+=15) rect(x+6+i,y+2,5,2,'#d18339');
  }
  // A single stage and a single clock keep the cell and the characters in place
  // while the captions advance. Every path can be scrubbed in either direction.
  function render(canvas, time) {
    g = canvas.getContext('2d');
    if (!g) return;

    const winter = phase(time,4.89,5.21);
    const enter = phase(time,1.02,1.47);
    const crawl = phase(time,1.45,1.92);
    const seal = phase(time,2.01,2.34);
    const develop = phase(time,2.37,2.89);
    const hatch = phase(time,2.77,3.06);
    const dose = phase(time,3.06,3.58);
    const dislodge = phase(time,3.23,3.69);
    const grow = phase(time,3.71,4.10);
    const board = phase(time,3.86,4.17);
    const opening = phase(time,4.18,4.42);
    const rise = phase(time,4.42,4.70);
    const glide = phase(time,4.70,4.96);
    const settle = phase(time,4.96,5.14);
    const winterDose = phase(time,5.13,5.50);
    const clear = phase(time,5.25,5.47);
    const cellX = 218, rim = 101, cellWidth = 106;

    backdrop(false);
    if (winter > 0) {
      g.globalAlpha = winter;
      backdrop(true);
      g.globalAlpha = 1;
    }
    chamber(cellX,rim,cellWidth,57);

    const arriving = phase(time,0,1.04);
    const leaving = phase(time,3.56,4.32);
    const carrierX = 181 + 45*arriving - 27*crawl + 196*leaving;
    const carrierY = 67 + 3*Math.sin(time*9) - 15*crawl - 8*leaving;
    const carrierSize = 1.10;
    const firstX = carrierX - 8*carrierSize, firstY = carrierY - 14*carrierSize;
    // Clear the cap vertically, then cross the rim before descending beside the cell.
    const newX = 274 - 92*glide;
    const newY = 132 - 70*rise + 75*settle;
    const newSize = .68 + .35*rise - .22*glide;

    // The original worker carries two mites. One enters the brood cell.
    bee(carrierX,carrierY,carrierSize,time,{startle:time>3.27 && time<3.84});
    const exposedX = carrierX - 20 + 129*dislodge;
    const exposedY = carrierY + 4 - 49*dislodge;
    if (time < 3.76) {
      g.globalAlpha = 1 - phase(time,3.42,3.76);
      mite(exposedX,exposedY,.44,time,time>3.23);
      g.globalAlpha = 1;
    }

    const motherX = mix(mix(firstX,228,enter) + 13*crawl,newX+5*newSize,board) + 48*clear;
    const motherY = mix(mix(firstY,97,enter) - 24*Math.sin(Math.PI*enter) + 40*crawl,newY-12*newSize,board) - 50*clear;
    const daughterX = mix(256,newX+21*newSize,board) + 69*clear;
    const daughterY = mix(141,newY-10*newSize,board) - 37*clear;

    g.globalAlpha = 1-grow;
    larva(282,133,1.02,develop);
    g.globalAlpha = grow;
    bee(newX,newY,newSize,time,{flip:true,tired:settle<.54,startle:winterDose>.33});
    g.globalAlpha = 1;

    for (let i=0;i<3;i++) {
      g.globalAlpha = phase(time,2.34+i*.09,2.58+i*.06)*(1-hatch);
      rect(249+i*5,139-i%2*3,3,4,cream);
    }
    g.globalAlpha = 1 - phase(time,5.40,5.50);
    const accompanying = .59 - .06*board;
    mite(motherX,motherY,accompanying,time,clear>.15);
    g.globalAlpha *= hatch;
    mite(daughterX,daughterY,.39,time,clear>.15);
    g.globalAlpha = 1;

    // Workers cap this same cell. The cap splits as the bee chews through.
    if (seal > 0 && winter < 1) {
      const appear = Math.round(seal * (cellWidth + 8));
      const gap = Math.round((cellWidth + 8) * opening * .72);
      const remnant = Math.round((cellWidth + 8 - gap) / 2);
      g.globalAlpha = 1-winter;
      if (gap===0) {
        cap(cellX-4,rim,appear);
      } else {
        cap(cellX-4,rim,remnant);
        cap(cellX+cellWidth+4-remnant,rim,remnant);
      }
      if(opening>0 && opening<1) for(let i=0;i<7;i++) {
        const dx = Math.round((i-3)*opening*13);
        const dy = Math.round(-44*Math.sin(Math.PI*opening) + (i%2===0 ? 12 : -4)*opening);
        rect(271+dx,rim+dy,3+i%3,3,i%2?wax:lightWax);
      }
      g.globalAlpha = 1;
    }

    treatment(dose,145,15,199,56);
    treatment(winterDose,354,88,-179,66);
    if (time>3.25 && time<3.64) mark(253,17,blue);
    if (time>4.37 && time<4.85) mark(newX-39,newY-27,cream,false);
    if (time>5.29 && time<5.47) mark(newX-36,newY-29,blue);
  }

  function treatment(progress, x, y, distance, spread) {
    if (progress<=0 || progress>=1) return;
    for (let i=0; i<21; i++) {
      const q = clamp((progress-i*.017)/.64);
      g.globalAlpha = Math.min(1,q*8,(1-q)*6);
      rect(Math.round(x+distance*q),y+(17*i)%spread,i%4===0?4:2,2,i%3===0?'#d4fff0':blue);
    }
    g.globalAlpha = 1;
  }

  let pending = false;
  let lastTime = -1;
  function paint() {
    pending = false;
    if (motion.matches) return;
    const bounds = story.getBoundingClientRect();
    if (bounds.bottom <= 0 || bounds.top > innerHeight) return;
    const time = Math.min(5.53, Math.max(0,-bounds.top/beats[0].offsetHeight));
    if (time === lastTime) return;
    lastTime = time;
    render(frame,time);
    const chapter = Math.floor(time);
    const local = time-chapter;
    const appear = chapter===0 ? 1 : phase(local,0,.12);
    const fade = chapter===subtitles.length-1 ? 1 : 1-phase(local,.88,1);
    subtitles.forEach((caption,i) => {caption.style.opacity = i===chapter ? appear*fade : 0;});
  }
  function schedule() {
    if (pending || motion.matches) return;
    pending = true;
    requestAnimationFrame(paint);
  }
  function syncMotion() {
    story.classList.toggle('is-playing', !motion.matches);
    lastTime = -1;
    paint();
  }
  const stills = [.75,1.61,2.62,3.34,4.63,5.31];
  canvases.forEach((canvas,i) => render(canvas,stills[i]));
  motion.addEventListener('change', syncMotion);
  addEventListener('scroll', schedule, {passive:true});
  addEventListener('resize', schedule);
  addEventListener('pageshow', schedule);
  syncMotion();
})();
