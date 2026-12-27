// Both illustrations are event driven. The GPU goes idle once the pointer settles.
(() => {
const noise = `
float grain(vec2 p){
 vec3 a=fract(vec3(p.xyx)*.1031);
 a+=dot(a,a.yzx+33.33);
 return fract((a.x+a.y)*a.z)-.5;
}
`;
const sky = {
  vertex: `
    attribute vec2 position;
    varying vec2 uv;
    void main(){
      uv=vec2(.5)+position*vec2(.5,-.5);
      gl_Position=vec4(position,0.,1.);
    }`,
  geometry: () => new Float32Array([-1,-1,3,-1,-1,3]),
  stride:2,
  fragment:`
    precision highp float;
    varying vec2 uv;
    uniform vec2 pointer;
    uniform float edge;
    ${noise}
    void main(){
      vec2 p=uv;
      float y=p.y;
      float x=p.x+.055*pointer.x*sin(y*5.);
      float sides=pow(abs(2.*x-1.),1.8);
      float t=y+(.17+.026*pointer.y)*sides+.04*sin(6.*x+3.*y);
      float w=t+.082*sin(7.*x-5.*t)+.026*sin(14.*x+6.*t);
      vec3 white=vec3(.99216,.98824,.97647);
      vec3 ice=vec3(.69,.85,.985);
      vec3 lilac=vec3(.825,.77,.99);
      vec3 dusk=vec3(.39,.398,.83);
      vec3 gold=vec3(1.,.945,.632);
      vec3 peach=vec3(1.,.58,.454);
      vec3 c=mix(white,mix(ice,lilac,x),smoothstep(.17,.55,t));
      c=mix(c,dusk,smoothstep(.35,.68,w));
      float r=y+.23*cos(x*4.27+.45)+.062*sin(x*11.-y*6.)-.038*pointer.y;
      c=mix(c,mix(gold,peach,smoothstep(.56,.78,r)),smoothstep(.43,.64,r));
      c=mix(c,mix(lilac,ice,x),smoothstep(.71,.95,w));
      float wing=y-.37+.21*pow(abs(x-.52),.8)+.11*sin(5.*x+2.7)+pointer.y*.04;
      c=mix(c,white,.16*exp(-abs(wing)*12.)*sides);
      c=mix(c,white,edge*smoothstep(.31,.6,y)*(1.-smoothstep(.1,.45,abs(x-.5)))*.64);
      float g=grain(gl_FragCoord.xy)*(.009+.067*smoothstep(.2,.6,t));
      gl_FragColor=vec4(mix(c+g,white,smoothstep(.66,.95,y)),1.);
    }`
};

// A stack of 42 individually curved sheets. Each row is a strip of triangles.
const sheets = {
  stride:3,
  geometry(){
    const pages = [];
    for(let i=0;i<42;i++) {
      for(let j=0;j<68;j++) {
        const a=j/68,b=(j+1)/68,t=i/41;
        pages.push(a,0,t, a,1,t, b,0,t, b,0,t, a,1,t, b,1,t);
      }
    }
    return new Float32Array(pages);
  },
  vertex:`
    attribute vec3 position;
    uniform vec2 pointer;
    varying vec3 paper;
    void main(){
      float u=position.x, v=position.y, t=position.z;
      float bend=sin(t*3.14159);
      float twist=pointer.x*.065;
      float x=.115+.585*u+.195*v +.104*bend*(u-.42) -.085*t;
      float y=.73+.085*u-.193*v;
      y-=t*(.33+.14*u) +.118*sin(5.5*u-1.6*t+.1+twist*5.)*(.45+.55*t);
      y-=(.11+pointer.y*.07)*t*u*u;
      x+=.05*sin(3.14*u)*t+.06*(u-.5)*t+twist*(t-.5);
      paper=position;
      // The canvas is 12% larger than its box, so a bent sheet never reaches the edge.
      gl_Position=vec4((2.*x-1.)/1.12,(1.-2.*y)/1.12,0.,1.);
    }`,
  fragment:`
    precision highp float;
    varying vec3 paper;
    uniform vec2 pointer;
    ${noise}
    void main(){
      float u=paper.x, v=paper.y, t=paper.z;
      float light=.49+.47*cos(6.7*u-1.7*t+.94+pointer.x*.46);
      vec3 deep=vec3(.45,.022,.09);
      vec3 vermilion=vec3(.985,.203,.115);
      vec3 coral=vec3(1.,.617,.42);
      vec3 c=mix(deep,vermilion,.14+light*.83);
      float ridge=1.-smoothstep(.002,.021,v);
      c=mix(c,coral,ridge*.67+.23*t);
      c=mix(c,vec3(1.,.813,.62),.65*(1.-smoothstep(.0,.004,u)));
      if(t>.999) {
        c=mix(vermilion,vec3(1.,.74,.53),light*.86+.16*v);
        c=mix(c,vec3(.68,.012,.06),.63*(1.-light)*(1.-v));
        c+=.07*pow(v,4.);
      }
      gl_FragColor=vec4(c+.068*grain(gl_FragCoord.xy),1.);
    }`
};

function render(canvas,config,host) {
  const gl=canvas.getContext('webgl',{alpha:true,antialias:config===sheets,depth:false,powerPreference:'low-power'});
  if(!gl) return;
  const program=gl.createProgram();
  for(const [type,source] of [[gl.VERTEX_SHADER,config.vertex],[gl.FRAGMENT_SHADER,config.fragment]]){
    const shader=gl.createShader(type);
    gl.shaderSource(shader,source);
    gl.compileShader(shader);
    if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) return;
    gl.attachShader(program,shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS)) return;
  gl.useProgram(program);
  const buffer=gl.createBuffer(), vertices=config.geometry();
  gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
  gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
  const a=gl.getAttribLocation(program,'position');
  const pointer=gl.getUniformLocation(program,'pointer'),edge=gl.getUniformLocation(program,'edge');
  gl.enableVertexAttribArray(a);
  gl.vertexAttribPointer(a,config.stride,gl.FLOAT,false,0,0);
  let frame=0,x=0,y=0,tx=0,ty=0;
  const motion=matchMedia('(prefers-reduced-motion: reduce)');
  function draw(){
    x+=(tx-x)*.12;
    y+=(ty-y)*.12;
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(pointer,x,y);
    gl.drawArrays(gl.TRIANGLES,0,vertices.length/config.stride);
    frame=Math.abs(tx-x)+Math.abs(ty-y)>.004 ? requestAnimationFrame(draw) : 0;
  }
  function resize(){
    const w=canvas.offsetWidth,h=canvas.offsetHeight;
    const dpr=Math.min(devicePixelRatio,2,Math.sqrt(2350000/(w*h)));
    canvas.width=Math.round(w*dpr);
    canvas.height=Math.round(h*dpr);
    gl.viewport(0,0,canvas.width,canvas.height);
    if(edge) gl.uniform1f(edge,w<650?1:0);
    cancelAnimationFrame(frame);
    draw();
    canvas.classList.add('painted');
  }
  new ResizeObserver(resize).observe(canvas);
  function point(a,b) {
    tx=a; ty=b;
    if(!frame) frame=requestAnimationFrame(draw);
  }
  host.addEventListener('pointermove',e=>{
    if(e.pointerType!=='mouse'||motion.matches) return;
    const r=host.getBoundingClientRect();
    point((e.clientX-r.left)*2/r.width-1,(e.clientY-r.top)*2/r.height-1);
  });
  host.addEventListener('pointerleave',()=>point(0,0));
  motion.addEventListener('change',()=>{x=y=0;point(0,0)});
  canvas.addEventListener('webglcontextlost',()=>{cancelAnimationFrame(frame);canvas.classList.remove('painted')});
}
render(document.querySelector('#sky'),sky,document.querySelector('.hero'));
const art=document.querySelector('#sheets');
const observe = new IntersectionObserver(([entry])=>{
  if(!entry.isIntersecting) return;
  observe.disconnect();
  render(art,sheets,art.parentElement);
},{rootMargin:'500px'});
observe.observe(art);
})();
