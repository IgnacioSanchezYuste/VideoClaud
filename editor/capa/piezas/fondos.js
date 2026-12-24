// Fondos: lo que hay detrás cuando no hay vídeo. Los que se mueven son sombreadores; los de papel se dibujan una vez.
import { Sombra } from '../base.js'
import { azar, crea, grano, lim, papel, pon } from '../nucleo.js'

const rgb = (c) => { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255].map((v) => v / 255) }
const luz = (c) => { const [r, g, b] = rgb(c); return 0.3 * r + 0.59 * g + 0.11 * b }
const CAB = `uniform vec3 c0,c1,c2,c3;uniform float t,prop,s;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float f4(vec2 p){float a=.5,r=0.;for(int i=0;i<4;i++){r+=a*n(p);p=p*2.03+17.1;a*=.5;}return r;}
vec4 fin(vec3 c){c+=(h(uv*917.+t)-.5)/110.;return vec4(clamp(c,0.,1.),1.);}\n`
const SOMBRAS = {
  // Manchas de color que respiran
  malla: `void main(){vec2 p=vec2(uv.x,uv.y*prop);float w=f4(p*1.6+vec2(t*.05,-t*.04)+s);p+=.35*(vec2(f4(p*1.3+s),f4(p*1.3+9.+s))-.5);
    vec3 c=c0;c=mix(c,c1,(1.-smoothstep(0.,.85,distance(p,vec2(.2+.18*sin(t*.31+s),prop*(.22+.1*cos(t*.27))))))*.4);c=mix(c,c2,(1.-smoothstep(0.,.95,distance(p,vec2(.85+.15*cos(t*.23),prop*(.72+.12*sin(t*.29+s))))))*.44);c=mix(c,c0,smoothstep(.45,.75,w)*.5);o=fin(c);}`,
  // Humo oscuro con un foco
  humo: `void main(){vec2 p=vec2(uv.x,uv.y*prop);float a=f4(p*2.2+vec2(t*.06,t*.09)+s),b=f4(p*4.+a*2.-t*.05);float l=1.-smoothstep(0.,1.1,distance(p,vec2(.5+.1*sin(t*.2),prop*.34)));
    o=fin(mix(c0,mix(c1,c0,.35),pow(a*b*2.4,1.5)*l*.62+l*.1));}`,
  // Rayos de sol girando
  rayos: `void main(){vec2 p=vec2(uv.x-.5,(uv.y-.46)*prop);float a=atan(p.y,p.x)/6.28318*22.+t*.35;float k=smoothstep(.48,.5,abs(fract(a)-.5)*2.);float d=length(p);o=fin(mix(mix(c0,c1,k),c0,smoothstep(.1,1.3,d)*.35));}`,
  // Ciclorama de estudio: pared y suelo sin esquina, con un foco
  estudio: `void main(){vec2 p=vec2(uv.x-.5,uv.y);float suelo=smoothstep(.66,.8,p.y);float l=1.-smoothstep(0.,.95,length(vec2(p.x*1.05,(p.y-.42)*prop*.62)));vec3 c=mix(c0*.72,mix(c0,c3,.5),l);c=mix(c,mix(c0*.86,c3,.32)*(1.-.5*smoothstep(.2,.75,abs(p.x))),suelo*.8);
    c=mix(c,c1,.10*(1.-smoothstep(0.,.6,distance(vec2(p.x,p.y),vec2(-.42+.03*sin(t*.4),.3)))));o=fin(c);}`,
  // Luces desenfocadas
  bokeh: `void main(){vec2 p=vec2(uv.x,uv.y*prop);vec3 c=mix(c0,c0*.6,uv.y);for(int i=0;i<16;i++){float k=float(i)+s;vec2 q=vec2(h(vec2(k,1.7)),h(vec2(k,9.1))*prop);q+=.05*vec2(sin(t*.3+k),cos(t*.23+k*2.));float r=.05+.11*h(vec2(k,3.3));float d=distance(p,q);float m=(1.-smoothstep(r*.86,r,d))*(.35+.65*smoothstep(r*.5,r,d));c+=mix(c1,c2,h(vec2(k,5.)))*m*.17*(.6+.4*sin(t*.8+k*3.));}o=fin(c);}`,
  // Tablero de madera
  madera: `void main(){vec2 p=vec2(uv.x,uv.y*prop);float tabla=floor(p.x*3.3);float y=p.y+h(vec2(tabla,2.))*7.;float v=n(vec2(p.x*42.+n(vec2(p.x*7.,y*1.1))*4.,y*2.2));float f=n(vec2(p.x*260.,y*6.));vec3 c=mix(c0*.62,c0*1.18,v*.62+f*.25+h(vec2(tabla,7.))*.2);c*=smoothstep(0.,.022,fract(p.x*3.3))*.5+.5;c*=1.-.62*smoothstep(.35,1.15,length(vec2(uv.x-.5,(uv.y-.45)*1.1))*1.35);o=fin(c);}`,
  ondas: `void main(){vec2 p=vec2(uv.x,uv.y*prop);float y=p.y+.05*sin(p.x*5.+t*.7)+.03*sin(p.x*11.-t*.5);float k=smoothstep(.46,.5,abs(fract(y*9.)-.5)*2.*.5+.25*sin(p.x*3.+t*.3));o=fin(mix(c0,c1,k));}`,
}

export default {
  fondo(e, ctx) {
    const { W, H } = ctx, V = ctx.vars(e), clase = e.fondo || (e.tono ? 'liso' : V['--escena']) || 'liso', n = crea('fondo escena f-' + clase), d = crea('capa'), a = e.color || V['--fondo'], vel = e.vel ?? 1
    n.append(d)
    const hoja = e.color || (e.fondo === 'papel' || /\bclaro\b/.test(ctx.estilo.clase) ? V['--papel'] : V['--fondo']) // en una paleta oscura, el papel de serie también es oscuro
    const c1 = e.color2 || V['--acento'], c2 = e.color3 || V['--acento2']
    let pinta = () => '', espera
    if (SOMBRAS[clase]) {
      const f = clase === 'madera' ? 1 : 0.5, s = new Sombra(W * f, H * f, CAB + SOMBRAS[clase]); d.append(s.n); s.n.style.cssText = `width:${W}px;height:${H}px`
      const v = { c0: rgb(a), c1: rgb(clase === 'rayos' && !e.color2 ? mezclaHex(a, c1, 0.5) : c1), c2: rgb(c2), c3: luz(a) > 0.5 ? [1, 1, 1] : rgb(mezclaHex(a, '#ffffff', 0.34)), prop: H / W, s: (ctx.semilla % 50) + 0.5 }
      const quieto = e.quieto || clase === 'madera'
      pinta = (t) => { const x = quieto ? 0 : t * vel; s.pinta({}, { ...v, t: x }); return pon(x, 3) }
    } else if (clase === 'papel') d.style.background = `url(${papel({ color: hoja, mancha: e.mancha ?? +(V['--mancha'] ?? 0.4), w: Math.round(W / 2), h: Math.round(H / 2), semilla: 3 + (e.semilla ?? 0) })}) center/cover`
    else if (clase === 'degradado') d.style.background = `linear-gradient(${e.angulo ?? 160}deg, ${a}, ${mezclaHex(a, c1, 0.55)})`
    else if (clase === 'rejilla' || clase === 'puntos' || clase === 'cuaderno') {
      const l = e.linea || (luz(a) > 0.5 ? 'rgba(0,0,0,.13)' : 'rgba(255,255,255,.12)'), g = e.paso ?? (clase === 'cuaderno' ? 62 : clase === 'puntos' ? 44 : 90)
      d.style.background = clase === 'puntos' ? `radial-gradient(circle at center, ${l} 3.4px, transparent 4px) 0 0/${g}px ${g}px, ${a}` : clase === 'cuaderno'
        ? `linear-gradient(90deg, transparent 118px, rgba(226,74,74,.55) 118px 121px, transparent 121px), linear-gradient(rgba(70,120,200,.32) 2px, transparent 2px) 0 24px/100% ${g}px, url(${papel({ color: V['--papel'], mancha: 0.25, w: 540, h: Math.round((540 * H) / W) })}) center/cover`
        : `linear-gradient(${l} 2px, transparent 2px) 0 0/${g}px ${g}px, linear-gradient(90deg, ${l} 2px, transparent 2px) 0 0/${g}px ${g}px, ${a}`
      if (clase !== 'cuaderno' && !e.quieto) { d.style.inset = `${-g}px`; pinta = (t) => { const x = pon((t * 14 * vel) % g, 1); d.style.transform = `translate(${x}px, ${x}px)`; return x } }
    } else if (clase === 'foto') {
      const m = ctx.medio(e); espera = m.espera; m.n.style.cssText = 'position:absolute;inset:-6%'; d.append(m.n); const oscuro = e.oscuro ?? 0.45, b = e.desenfoque ?? 26
      m.n.style.filter = `blur(${b}px) brightness(${1 - oscuro})`
      pinta = (t) => { const z = 1 + 0.05 * (e.vel ?? 1) * lim(t / Math.max(1, e.dura)); m.n.style.transform = `scale(${pon(z, 4)})`; return m.pinta(t, e.en) + pon(z, 4) }
    } else if (clase === 'trama') {
      const r = azar(ctx.semilla), l = luz(a) > 0.5 ? '0,0,0' : '255,255,255'
      d.style.background = `radial-gradient(circle at ${20 + r() * 60}% ${20 + r() * 60}%, rgba(${l},.16) 0, transparent 60%), radial-gradient(circle at center, rgba(${l},.2) 28%, transparent 31%) 0 0/13px 13px, ${a}`
    } else if (clase === 'liso') d.style.background = a
    else throw Error(`No existe el fondo «${clase}». Hay: liso, degradado, papel, cuaderno, rejilla, puntos, trama, foto, ${Object.keys(SOMBRAS).join(', ')}`)
    if (e.vineta ?? (clase === 'papel')) { const v = crea('capa'); v.style.background = `radial-gradient(ellipse at 50% 42%, transparent 45%, rgba(${luz(clase === 'papel' ? hoja : a) > 0.5 ? '70,45,20' : '0,0,0'},${typeof e.vineta === 'number' ? e.vineta : 0.24}))`; n.append(v) }
    return { n, espera, fondo: true, cubre: true, pinta, luz: clase === 'foto' ? 0.1 : luz(clase === 'papel' ? hoja : clase === 'cuaderno' ? V['--papel'] : a) }
  },
}
export const mezclaHex = (a, b, k) => { const x = rgb(a), y = rgb(b); return '#' + x.map((v, i) => Math.round((v + (y[i] - v) * k) * 255).toString(16).padStart(2, '0')).join('') }
export { rgb, luz }
void grano
