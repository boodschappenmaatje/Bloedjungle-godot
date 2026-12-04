import * as THREE from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
const $=id=>document.getElementById(id);
const cv=$('cv'),renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));
const scene=new THREE.Scene();scene.background=new THREE.Color(0x4a5a3c);
scene.add(new THREE.HemisphereLight(0xdfe8ff,0x4a4030,1.6));
const sun=new THREE.DirectionalLight(0xfff0d0,2.4);sun.position.set(4,8,5);scene.add(sun);
const grid=new THREE.GridHelper(20,40,0x8a9a70,0x5f6e4c);scene.add(grid);
const camera=new THREE.PerspectiveCamera(40,1,0.05,500);const controls=new OrbitControls(camera,cv);controls.enableDamping=true;
let root=null,mixer=null,actions={},clips=[],cur=null,playing=true,rig=null,box=new THREE.Box3(),mode='orbit';
const clock=new THREE.Clock();
function resize(){const w=cv.clientWidth,h=cv.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
addEventListener('resize',resize);
function frame(){const s=box.getSize(new THREE.Vector3()),c=box.getCenter(new THREE.Vector3());const r=Math.max(s.x,s.y,s.z);
 controls.target.copy(c);
 if(mode==='orbit'){camera.fov=40;camera.position.set(c.x+r*1.1,c.y+r*0.7,c.z+r*1.6);}
 else{camera.fov=58;camera.position.set(c.x,c.y+r*2.6,c.z+r*1.5);}
 camera.updateProjectionMatrix();controls.update();}
function play(name){cur=name;if(mixer)mixer.stopAllAction();const a=actions[name];if(!a)return;a.reset();a.setLoop(/loop|stil|lopen|rennen/i.test(name)?THREE.LoopRepeat:THREE.LoopRepeat,Infinity);a.play();playing=true;$('pp').textContent='Pauze';
 document.querySelectorAll('#clips button').forEach(b=>b.classList.toggle('on',b.dataset.n===name));}
async function laad(){
 const q=new URLSearchParams(location.search),glb=q.get('glb');if(!glb){$('titel').textContent='Geen model (?glb=...)';return;}
 const g=await new GLTFLoader().loadAsync(glb);root=g.scene;scene.add(root);
 root.updateMatrixWorld(true);box.setFromObject(root);
 let tri=0,mats=new Set();root.traverse(o=>{if(o.isMesh){const ge=o.geometry;tri+=(ge.index?ge.index.count:ge.attributes.position.count)/3;[].concat(o.material).forEach(m=>mats.add(m));}});
 $('titel').textContent=glb.replace(/^.*\//,'');
 $('info').textContent=`${Math.round(tri).toLocaleString('nl')} driehoeken · ${mats.size} materialen · ${g.animations.length} animaties · ${box.getSize(new THREE.Vector3()).toArray().map(v=>v.toFixed(2)).join(' × ')} m`;
 mixer=new THREE.AnimationMixer(root);clips=g.animations;
 for(const c of clips){actions[c.name]=mixer.clipAction(c);const b=document.createElement('button');b.textContent=c.name.replace(/-loop$/,'');b.dataset.n=c.name;b.onclick=()=>play(c.name);$('clips').appendChild(b);}
 if(!clips.length){$('clips').textContent='Geen animaties in dit model.';}
 grid.position.y=box.min.y;frame();
 const eerste=clips.find(c=>/^(stil|idle)/i.test(c.name))||clips[0];if(eerste)play(eerste.name);
 window.__IMPORTER_READY__=true;
 window.__IMPORTER_TEST__={clips:()=>clips.map(c=>c.name),play,tijd:()=>actions[cur]?.time??0,naam:()=>cur,playing:()=>playing,tri:()=>tri};
}
$('pp').onclick=()=>{playing=!playing;$('pp').textContent=playing?'Pauze':'Verder';if(mixer)mixer.timeScale=playing?Number($('sp').value):0;};
$('rs').onclick=()=>{if(cur)play(cur);};
$('sp').onchange=()=>{if(mixer&&playing)mixer.timeScale=Number($('sp').value);};
$('tl').oninput=()=>{const a=actions[cur];if(!a)return;playing=false;$('pp').textContent='Verder';mixer.timeScale=0;a.time=a.getClip().duration*$('tl').value/1000;mixer.update(0);};
$('cam1').onclick=()=>{mode='orbit';$('cam1').classList.add('on');$('cam2').classList.remove('on');frame();};
$('cam2').onclick=()=>{mode='game';$('cam2').classList.add('on');$('cam1').classList.remove('on');frame();};
$('rig').onclick=()=>{if(!root)return;if(rig){scene.remove(rig);rig=null;$('rig').classList.remove('on');}else{root.traverse(o=>{if(o.isSkinnedMesh&&!rig){rig=new THREE.SkeletonHelper(o.skeleton.bones[0].parent||root);scene.add(rig);}});$('rig').classList.toggle('on',!!rig);}};
function loop(){requestAnimationFrame(loop);const dt=clock.getDelta();if(mixer&&playing)mixer.update(dt);
 const a=actions[cur];if(a&&playing)$('tl').value=1000*(a.time%a.getClip().duration)/a.getClip().duration;
 if(a)$('tt').textContent=`${a.time.toFixed(2)} / ${a.getClip().duration.toFixed(2)} s`;
 controls.update();renderer.render(scene,camera);}
resize();loop();laad().catch(e=>{$('titel').textContent='Laden mislukt';$('info').textContent=String(e);});
