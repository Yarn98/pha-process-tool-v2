/* Shared three.js stage for the Blender equipment players (window.PHAMachineViewer).
   Owns what every machine view needs: renderer, factory surroundings and shadows,
   GLB loading with machine metadata, motion-group animation clips, camera framing,
   visibility/resize observation and disposal. Players keep their own UI. The look of
   surfaces, floor and final image lives in machine-surfaces.js. */
(function(){
  'use strict';
  const VENDOR='./vendor/three-0.185.1/';
  let imports=null;
  function modules(){
    imports||=Promise.all([import('three'),import(VENDOR+'examples/jsm/loaders/GLTFLoader.js'),import(VENDOR+'examples/jsm/controls/OrbitControls.js')])
      .then(([THREE,{GLTFLoader},{OrbitControls}])=>({THREE,GLTFLoader,OrbitControls}));
    return imports;
  }
  const surfaces=()=>window.PHAMachineSurfaces;
  // Reflections when the hall assets cannot be loaded: a dim room with emissive softboxes.
  function studioEnvironment(THREE,renderer){
    const room=new THREE.Scene(),panel=(w,h,position,rotation,intensity)=>{
      const mesh=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({color:0xffffff,side:THREE.DoubleSide}));
      mesh.material.color.setScalar(intensity);mesh.position.set(...position);mesh.rotation.set(...rotation);room.add(mesh);
    };
    room.add(new THREE.Mesh(new THREE.BoxGeometry(14,7,14),new THREE.MeshBasicMaterial({color:0x8c8a84,side:THREE.BackSide})));
    panel(8,4,[0,3.4,0],[Math.PI/2,0,0],5);
    panel(4,2.4,[-6.9,1.4,0],[0,Math.PI/2,0],2.6);
    panel(4,2.4,[6.9,1.6,-1],[0,-Math.PI/2,0],2.2);
    panel(6,2,[0,1.4,6.9],[0,Math.PI,0],1.8);
    const generator=new THREE.PMREMGenerator(renderer),texture=generator.fromScene(room,.035).texture;
    generator.dispose();room.traverse(node=>{node.geometry?.dispose();node.material?.dispose();});
    return texture;
  }
  // Long enough to keep a 7 m line from bulging, short enough to read as a photograph taken in the hall.
  const FOV=30;
  // Free camera: closest and farthest view (metres; share of the fitted distance), height above the floor and room
  // around the machine for the orbit centre (metres), and one press of a view button (radians; share of the picture).
  const NEAREST=.1,FARTHEST=.6,ABOVE_FLOOR=.12,AROUND=1,TURN=Math.PI/15,SHIFT=.12;
  /* One WebGL stage per player. options: exposure, onContextLost. The machine stands in the rendered factory hall;
     without its assets (offline, blocked) the plain studio keeps the model usable. */
  async function createStage(options={}){
    const {THREE,GLTFLoader,OrbitControls}=await modules();
    const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});
    try{
      renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
      renderer.setClearColor(0xdedcd4);renderer.outputColorSpace=THREE.SRGBColorSpace;
      renderer.toneMapping=surfaces()?.film(THREE)??THREE.AgXToneMapping;renderer.toneMappingExposure=options.exposure??1.4;
      renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;
      const scene=new THREE.Scene(),software=!!surfaces()?.isSoftware(renderer);
      let studio=null,finish=null,hall=null,ground;
      try{studio=await surfaces().load(THREE);}
      catch(error){console.warn('Factory surroundings unavailable. Showing the plain studio.',error?.message);}
      if(studio){
        const generator=new THREE.PMREMGenerator(renderer);scene.environment=generator.fromEquirectangular(studio.light).texture;generator.dispose();
        scene.environmentIntensity=1.25;
        hall=surfaces().createHall(THREE,studio);ground=surfaces().createFloor(THREE,studio);scene.add(hall,ground);
        if(!software)finish=surfaces().createFinish(THREE,renderer);
      }else{
        scene.environment=studioEnvironment(THREE,renderer);scene.environmentIntensity=.9;
        ground=new THREE.Mesh(new THREE.PlaneGeometry(1,1),new THREE.ShadowMaterial({opacity:.16}));
        ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;ground.name='PHAStageGround';scene.add(ground);
      }
      // The high bays above the aisle: one shadow-casting key, the hall image supplies the rest.
      const key=new THREE.DirectionalLight(0xfff3e2,studio?2.1:2.2);
      key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.bias=-.0003;key.shadow.normalBias=.018;key.shadow.radius=5;
      scene.add(key,key.target);
      const camera=new THREE.PerspectiveCamera(FOV,2,.05,80);
      const controls=new OrbitControls(camera,renderer.domElement);
      controls.minDistance=NEAREST;
      renderer.domElement.setAttribute('role','img');
      renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();options.onContextLost?.();});
      const stage={THREE,renderer,scene,camera,controls,keyLight:key,ground,hall,studio,finish,software,loader:new GLTFLoader(),framing:{base:10},subject:null};
      freeCamera(stage);return stage;
    }catch(error){renderer.dispose();throw error;}
  }
  // Shadow flags and the Blender metadata contract (MachineControls.pha_machine) of a loaded GLB.
  function prepareModel(root){
    root.traverse(node=>{if(node.isMesh){node.castShadow=!node.material.transparent;node.receiveShadow=true;}});
    const raw=root.getObjectByName('MachineControls')?.userData.pha_machine;
    if(!raw)return null;
    // A malformed authored rig should reach the player's fallback with its parse error.
    return JSON.parse(raw);
  }
  /* Place a newly loaded model on the stage: surface detail, shadow frustum, floor and hall around its footprint.
     Returns the model's own stage data; show() it again when a cached model comes back. */
  function settle(stage,root){
    const {THREE}=stage,box=new THREE.Box3();
    root.updateMatrixWorld(true);
    // Measured from the vertices: a joined part that keeps a slanted rotation has a far larger bounding box, and the
    // whole line would stand above a floor placed under that box.
    root.traverse(node=>{if(node.isMesh&&!/^(Floor|PHAHeat)/.test(node.name))box.expandByObject(node,true);});
    const display=stage.studio?surfaces().dress(THREE,root,stage.studio):null;
    // Signs and name plates are one shared label image: without it they would be blank stickers.
    if(!stage.studio)root.traverse(node=>{if(node.isMesh&&/^Decal/.test(node.material.name))node.visible=false;});
    return {box,display,contact:null};
  }
  function show(stage,root,setting){
    const {THREE,keyLight,ground,hall,studio}=stage,{box}=setting;if(box.isEmpty())return;
    const center=box.getCenter(new THREE.Vector3()),size=box.getSize(new THREE.Vector3()),reach=Math.max(size.x,size.z,size.y)*.58+.5;
    keyLight.target.position.copy(center);
    keyLight.position.copy(center).add(new THREE.Vector3(-.42,1,.52).normalize().multiplyScalar(reach*2.4));
    Object.assign(keyLight.shadow.camera,{left:-reach,right:reach,top:reach,bottom:-reach,near:.1,far:reach*5});
    keyLight.shadow.camera.updateProjectionMatrix();keyLight.target.updateMatrixWorld();
    const floorY=Math.min(0,box.min.y);
    stage.subject={root,floor:floorY,room:new THREE.Box3(new THREE.Vector3(box.min.x-AROUND,floorY,box.min.z-AROUND),box.max.clone().addScalar(AROUND))};
    if(!studio){ground.position.set(center.x,box.min.y-.002,center.z);ground.scale.set(size.x*1.6+2,size.z*2.4+2,1);return;}
    const half=new THREE.Vector2(size.x/2,size.z/2),uniforms=ground.userData.uniforms;
    setting.contact||=surfaces().contactShadow(THREE,stage.renderer,root,center,half);
    uniforms.phaContact.value=setting.contact.texture;uniforms.phaBox.value.set(center.x,center.z,half.x,half.y);
    // Fade out well before the panorama's own walls and walkway begin.
    uniforms.phaFade.value.set(1.4,Math.max(2.6,Math.min(5,10-half.x)));
    ground.position.set(center.x,floorY-.002,center.z);ground.scale.set(size.x+11,size.z+11,1);
    hall.position.set(center.x,floorY-.002,center.z);
  }
  /* Regroup every track of every clip by the nearest ancestor's userData.motion_group.
     Blender exports one clip per animated object; groups let one mechanism be posed alone.
     Tracks without a group go to `fallback` when given, otherwise they are dropped. */
  function groupClips(THREE,root,clips,fallback){
    const byName=new Map();root.traverse(node=>{byName.set(node.name,node);byName.set(node.uuid,node);});
    const groupOf=node=>{while(node&&!node.userData.motion_group)node=node.parent;return node?.userData.motion_group||fallback;};
    const tracks={};
    for(const clip of clips)for(const track of clip.tracks){
      const key=groupOf(byName.get(THREE.PropertyBinding.parseTrackName(track.name).nodeName));
      if(key)(tracks[key]||=[]).push(track);
    }
    const groups=new Map();
    for(const [key,list] of Object.entries(tracks)){
      const clip=new THREE.AnimationClip(key,-1,list),mixer=new THREE.AnimationMixer(root);
      mixer.clipAction(clip).play();groups.set(key,{mixer,clip,duration:clip.duration,tracks:list.length});
    }
    return groups;
  }
  /* Camera distance that shows at least spanX wide and spanY tall around the orbit target, padded by `pad`.
     Zoom 1 is that distance and zoom n is n times closer, so views keep their framing when the viewport changes. */
  const zoomOf=stage=>Math.round(1e6*stage.framing.base/Math.max(1e-6,stage.camera.position.distanceTo(stage.controls.target)))/1e6;
  function fitFrame(stage,width,height,spanX,spanY=0,pad=1){
    const {camera,controls,framing}=stage,ratio=width/height,zoom=zoomOf(stage);
    camera.aspect=ratio;camera.updateProjectionMatrix();
    framing.base=Math.max(spanY,spanX/ratio)*pad/(2*Math.tan(FOV*Math.PI/360));
    controls.maxDistance=framing.base/FARTHEST;
    if(camera.position.distanceToSquared(controls.target)>0)aim(stage,{zoom});
  }
  // Look at `target` from the direction of `position`; omitted parts keep the current view.
  function aim(stage,{target,position,zoom=1}){
    const {THREE,camera,controls,framing}=stage,centre=target?new THREE.Vector3(...target):controls.target.clone();
    const direction=(position?new THREE.Vector3(...position):camera.position.clone()).sub(centre).normalize();
    controls.target.copy(centre);camera.position.copy(centre).addScaledVector(direction,framing.base/zoom);
    controls.update();
  }
  /* The visitor may look from any side and height, move along the line and close in on a part. The camera only stays
     above the floor and its orbit centre stays around the machine. */
  function freeCamera(stage){
    const {THREE,camera,controls,renderer}=stage,canvas=renderer.domElement,follow=controls.update.bind(controls),correction=new THREE.Vector3();
    // The lowest direction that keeps the camera above the floor at its present distance.
    const holdFloor=()=>{
      const drop=(stage.subject.floor+ABOVE_FLOOR-controls.target.y)/Math.max(NEAREST,camera.position.distanceTo(controls.target));
      controls.maxPolarAngle=Math.acos(Math.min(1,Math.max(-1,drop)));
    };
    controls.update=delta=>{
      if(!stage.subject)return follow(delta);
      holdFloor();
      const changed=follow(delta),{min,max}=stage.subject.room;
      correction.copy(controls.target).clamp(min,max).sub(controls.target);
      controls.target.add(correction);camera.position.add(correction);
      // Zooming out or moving down may have brought the camera to the floor.
      holdFloor();return follow()||changed;
    };
    let wheeled=-Infinity;
    // Before OrbitControls handles the same event: zoom in on what the pointer shows, zoom out from the view centre.
    canvas.addEventListener('wheel',event=>{
      const closer=event.deltaY<0;controls.zoomToCursor=closer;controls.zoomSpeed=1.8;
      if(closer&&event.timeStamp-wheeled>250)reachFor(stage,event);
      wheeled=event.timeStamp;
    },{capture:true,passive:true});
    canvas.addEventListener('pointerdown',event=>{
      if(event.pointerType==='touch'&&!event.isPrimary){controls.zoomToCursor=false;controls.zoomSpeed=1;reachFor(stage,event);}
    },true);
    canvas.addEventListener('dblclick',event=>{
      const point=surfaceAt(stage,event);if(!point)return;
      const {forward,depth}=depthOf(stage,point);
      controls.target.copy(point);camera.position.copy(point).addScaledVector(forward,-depth);controls.update();
    });
  }
  // The part under the pointer; panes and see-through film do not count.
  function surfaceAt(stage,event){
    const {THREE,camera,renderer,subject}=stage,area=renderer.domElement.getBoundingClientRect(),solid=[];
    if(!subject)return null;
    subject.root.traverseVisible(node=>{if(node.isMesh&&!node.material.transparent)solid.push(node);});
    const caster=new THREE.Raycaster();
    caster.setFromCamera(new THREE.Vector2((event.clientX-area.left)/area.width*2-1,1-(event.clientY-area.top)/area.height*2),camera);
    return caster.intersectObjects(solid,false)[0]?.point||null;
  }
  function depthOf(stage,point){
    const {THREE,camera}=stage,forward=camera.getWorldDirection(new THREE.Vector3());
    return {forward,depth:point.clone().sub(camera.position).dot(forward)};
  }
  // Bring the orbit centre to the depth of the part under the pointer without changing the picture, so that zooming
  // ends in front of that part instead of passing through it.
  function reachFor(stage,event){
    const point=surfaceAt(stage,event);if(!point)return;
    const {forward,depth}=depthOf(stage,point),centre=stage.camera.position.clone().addScaledVector(forward,depth);
    if(depth>NEAREST&&stage.subject.room.containsPoint(centre))stage.controls.target.copy(centre);
  }
  const VIEW_BUTTONS=[['left','◀','왼쪽으로 돌기','왼쪽으로 이동','Turn left','Move left'],['up','▲','시점 높이기','위로 이동','Raise the view','Move up'],
    ['down','▼','시점 낮추기','아래로 이동','Lower the view','Move down'],['right','▶','오른쪽으로 돌기','오른쪽으로 이동','Turn right','Move right'],
    ['in','＋','확대','확대','Zoom in','Zoom in'],['out','－','축소','축소','Zoom out','Zoom out']];
  /* Put the picture into a player's viewport together with its view buttons: the same moves for a finger, a touch pad
     or the keyboard. The switch makes dragging and the arrows shift the view instead of turning it. */
  function mountView(stage,viewport,locale){
    const {THREE,controls,renderer}=stage,canvas=renderer.domElement,en=locale==='en',pad=document.createElement('div');
    pad.className='view-pad';pad.setAttribute('role','group');pad.setAttribute('aria-label',en?'Camera view':'시점 조작');
    pad.innerHTML=`<button type="button" data-view="shift">${en?'Move':'이동'}</button>`+VIEW_BUTTONS.map(([key,sign])=>`<button type="button" data-view="${key}">${sign}</button>`).join('');
    const shifting=()=>controls.mouseButtons.LEFT===THREE.MOUSE.PAN;
    const label=()=>{
      const on=shifting(),toggle=pad.firstElementChild;
      toggle.setAttribute('aria-pressed',String(on));toggle.title=en?'Drag moves the view instead of turning it':'끌 때 회전 대신 시점을 이동';
      viewport.classList.toggle('is-shifting',on);
      for(const [key,,...names] of VIEW_BUTTONS){
        const button=pad.querySelector(`[data-view="${key}"]`),name=names[(en?2:0)+(on?1:0)];button.setAttribute('aria-label',name);button.title=name;
      }
    };
    const move={left:[1,0],right:[-1,0],up:[0,1],down:[0,-1]};
    pad.onclick=event=>{
      const key=event.target.closest('button')?.dataset.view;if(!key)return;
      controls.zoomToCursor=false;
      if(key==='shift'){
        const on=!shifting();controls.mouseButtons.LEFT=on?THREE.MOUSE.PAN:THREE.MOUSE.ROTATE;controls.touches.ONE=on?THREE.TOUCH.PAN:THREE.TOUCH.ROTATE;label();
      }else if(key==='in')controls.dollyIn(.8);else if(key==='out')controls.dollyOut(.8);
      else if(shifting())controls.pan(move[key][0]*SHIFT*canvas.clientWidth,move[key][1]*SHIFT*canvas.clientHeight);
      else{controls.rotateLeft(move[key][0]*TURN);controls.rotateUp(move[key][1]*TURN);}
    };
    label();viewport.replaceChildren(canvas,pad);
  }
  const cameraHint=locale=>locale==='en'
    ?'Drag to turn, also up and down · Right-drag or two fingers to move · Wheel/pinch to zoom · Double-click a part to centre it'
    :'드래그: 상하좌우 회전 · 오른쪽 버튼/두 손가락 드래그: 이동 · 휠/두 손가락 벌리기: 확대 · 더블클릭: 그 부품을 중심으로';
  // Resize + visibility observation for a player host; returns a disconnect function.
  function watch(host,{onResize,onVisible,threshold=.02}){
    const resize=new ResizeObserver(()=>onResize()),visible=new IntersectionObserver(entries=>onVisible(!!entries[0]?.isIntersecting),{threshold});
    resize.observe(host);visible.observe(host);
    return ()=>{resize.disconnect();visible.disconnect();};
  }
  function materialsOf(root){
    const materials=new Set();
    root.traverse(node=>{if(node.material)(Array.isArray(node.material)?node.material:[node.material]).forEach(mat=>materials.add(mat));});
    return materials;
  }
  function disposeModel(root){
    const geometries=new Set();root.traverse(node=>{if(node.geometry)geometries.add(node.geometry);});
    geometries.forEach(item=>item.dispose());materialsOf(root).forEach(item=>item.dispose());
  }
  function drawStage(stage,camera){
    if(stage.finish&&stage.governor?.finished!==false)stage.finish.render(stage.scene,camera,camera.position.distanceTo(stage.controls.target));
    else stage.renderer.render(stage.scene,camera);
  }
  /* Frame-cost governor. On software-rendered or weak GPUs the frame commit after a render can
     block the page for hundreds of milliseconds, freezing scrolling and clicks. The render call
     itself returns quickly, so the governor measures the real cost as the interval from a
     rendered frame to the next animation-frame tick (observe), ignoring the first frames after a
     model change (shader compilation). It steps quality down in proportion to that cost
     (resolution, then image pass, surface detail and shadows, then frame pacing) and, once pacing is active, waits at least
     twice the frame cost between playback frames so input always gets a turn. Playback time
     still follows the wall clock, so motion speed is unchanged. */
  const QUALITY=[{fine:true,shadows:true,dpr:1.5,pace:0},{fine:true,shadows:true,dpr:1,pace:0},{fine:false,shadows:false,dpr:1,pace:50},{fine:false,shadows:false,dpr:.75,pace:120}];
  const STEP_MS=[28,60,160],WARMUP_FRAMES=4;
  function createGovernor(stage,{onQualityChange}={}){
    const {renderer,scene}=stage,state={level:0,cost:0,rendered:-Infinity,measure:false,warmup:WARMUP_FRAMES,samples:0};
    function apply(level){
      const quality=QUALITY[level];state.level=level;state.samples=0;
      if(renderer.shadowMap.enabled!==quality.shadows){
        renderer.shadowMap.enabled=quality.shadows;
        materialsOf(scene).forEach(mat=>{mat.needsUpdate=true;});
      }
      renderer.setPixelRatio(Math.min(devicePixelRatio,quality.dpr));surfaces()?.setDetail(quality.fine);
      state.warmup=quality.shadows?state.warmup:2;   // material recompiles after a shadow toggle
      onQualityChange?.(level);
    }
    // A software rasteriser starts at the affordable level instead of freezing the page while it is measured.
    if(stage.software)apply(2);else surfaces()?.setDetail(true);
    return {
      get level(){return state.level;},
      get finished(){return QUALITY[state.level].fine;},
      get cost(){return state.cost;},
      // Restart the warm-up window, e.g. after a new model enters the scene.
      reset(){state.warmup=WARMUP_FRAMES;state.measure=false;},
      // Call at the start of each animation-frame tick with its timestamp.
      observe(now){
        if(!state.measure)return;
        state.measure=false;
        if(state.warmup>0){state.warmup--;return;}
        const cost=now-state.rendered;
        state.cost=state.cost?state.cost*.7+cost*.3:cost;state.samples++;
        const wanted=state.cost>STEP_MS[2]?3:state.cost>STEP_MS[1]?2:state.cost>STEP_MS[0]?state.level+1:state.level;
        if(state.samples>=3&&wanted>state.level)apply(Math.min(QUALITY.length-1,wanted));
      },
      // True when the next playback frame may be drawn without starving input handling.
      due(now){const pace=QUALITY[state.level].pace;return !pace||now-state.rendered>=Math.max(pace,state.cost*2);},
      // `continuous` marks frames of an animation loop, whose next tick measures the frame cost.
      render(camera,now=performance.now(),continuous=false){
        drawStage(stage,camera);state.rendered=now;state.measure=continuous;
      }
    };
  }
  // Compile shaders off the main thread where the driver allows it, before the first frame.
  async function warm(stage,root){
    if(!stage.renderer.compileAsync)return;
    try{await stage.renderer.compileAsync(root,stage.camera,stage.scene);}
    catch(error){
      // The ordinary first render still compiles shaders on drivers without async support.
      console.warn('3D shader warm-up unavailable. Compiling on first render.',error?.name);
    }
  }
  /* Sequential, colour-vision-safe temperature scale (inferno family, light -> dark): lightness alone
     orders the values, so the map stays readable without hue discrimination. */
  const HEAT_STOPS=['#fcffa4','#f6d746','#fca50a','#f1711f','#cf4446','#a52c60'];
  function heatColor(THREE,t){
    const x=Math.min(1,Math.max(0,t))*(HEAT_STOPS.length-1),i=Math.min(HEAT_STOPS.length-2,Math.floor(x));
    return new THREE.Color(HEAT_STOPS[i]).lerp(new THREE.Color(HEAT_STOPS[i+1]),x-i);
  }
  const heatGradient=()=>'linear-gradient(90deg,'+HEAT_STOPS.join(',')+')';
  function hatchTexture(THREE){
    const canvas=document.createElement('canvas');canvas.width=canvas.height=32;
    const g=canvas.getContext('2d');g.fillStyle='#d9d5cb';g.fillRect(0,0,32,32);g.strokeStyle='#8f8b82';g.lineWidth=5;
    for(const o of [-32,0,32]){g.beginPath();g.moveTo(o,32);g.lineTo(o+32,0);g.stroke();}
    const texture=new THREE.CanvasTexture(canvas);texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.repeat.set(6,2);texture.colorSpace=THREE.SRGBColorSpace;
    return texture;
  }
  // Concatenate non-indexed copies of simple geometries (positions and normals only).
  function mergeGeometries(THREE,parts){
    const flat=parts.map(part=>part.index?part.toNonIndexed():part),merged=new THREE.BufferGeometry();
    for(const name of ['position','normal']){
      const arrays=flat.map(part=>part.getAttribute(name).array),out=new Float32Array(arrays.reduce((n,a)=>n+a.length,0));
      let offset=0;for(const array of arrays){out.set(array,offset);offset+=array.length;}
      merged.setAttribute(name,new THREE.BufferAttribute(out,3));
    }
    parts.forEach(part=>part.dispose());
    return merged;
  }
  /* Unlit data overlay for zone temperatures. Geometry comes from the GLB metadata in world
     coordinates of the rest pose and is parented to the moving node it belongs to, so bands follow
     the carriage or the moving mould. update(values) takes key -> {t: 0..1 | null, outline: bool};
     a null t is drawn grey-hatched ("not entered"), outline marks values outside the reference. */
  function createHeatOverlay(stage,root,zones){
    const {THREE}=stage,hatch=hatchTexture(THREE),items=[];
    for(const zone of zones){
      let geometry;const arc=zone.full?[0,Math.PI*2]:[Math.PI/2,Math.PI];
      if(zone.shape==='box'){
        const min=new THREE.Vector3(...zone.min),max=new THREE.Vector3(...zone.max),size=max.clone().sub(min);
        geometry=new THREE.BoxGeometry(Math.abs(size.x),Math.abs(size.y),Math.abs(size.z));
        geometry.translate(...min.clone().add(max).multiplyScalar(.5).toArray());
      }else if(zone.shape==='roll_ends'){
        // Two bands at the ends of a roll whose axis runs across the line (three.js Z): the face stays visible.
        const parts=[zone.z[0]+zone.width/2,zone.z[1]-zone.width/2].map(z=>{
          const band=new THREE.CylinderGeometry(zone.r,zone.r,zone.width,40,1,true);band.rotateX(Math.PI/2);band.translate(zone.x,zone.y,z);return band;
        });
        geometry=mergeGeometries(THREE,parts);
      }else if(zone.shape==='vband'){
        // Vertical band (annular die, parison head): the non-operator half, or all round (zone.full) on a solid body.
        geometry=new THREE.CylinderGeometry(zone.r,zone.r,zone.y[1]-zone.y[0],40,1,true,...arc);
        geometry.translate(zone.center[0],(zone.y[0]+zone.y[1])/2,zone.center[1]);
      }else{
        // Rear half only (three.js -Z is the machine's non-operator side), keeping the cutaway open; zone.full wraps
        // a part that has no cutaway.
        geometry=new THREE.CylinderGeometry(zone.r,zone.r,zone.x[1]-zone.x[0],40,1,true,...arc);
        geometry.rotateZ(-Math.PI/2);geometry.translate((zone.x[0]+zone.x[1])/2,zone.center[0],zone.center[1]);
      }
      const material=new THREE.MeshBasicMaterial({color:0xcccccc,transparent:true,opacity:.92,side:THREE.DoubleSide,toneMapped:false,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
      const mesh=new THREE.Mesh(geometry,material);mesh.name='PHAHeat_'+zone.key;mesh.renderOrder=5;mesh.visible=false;
      const edges=new THREE.LineSegments(new THREE.EdgesGeometry(geometry,25),new THREE.LineBasicMaterial({color:0x1a1814,toneMapped:false}));
      edges.visible=false;mesh.add(edges);
      (zone.parent&&root.getObjectByName(zone.parent)||root).add(mesh);
      items.push({key:zone.key,mesh,edges});
    }
    return {
      keys:items.map(item=>item.key),
      setVisible(on){items.forEach(item=>{item.mesh.visible=on;});},
      update(values){
        for(const item of items){
          const value=values[item.key],material=item.mesh.material;
          if(!value||value.t==null){material.map=hatch;material.color.set(0xffffff);}
          else{material.map=null;material.color.copy(heatColor(THREE,value.t));}
          material.needsUpdate=true;item.edges.visible=!!value?.outline;
        }
      },
      colorOf:t=>'#'+heatColor(THREE,t).getHexString(),
      dispose(){items.forEach(item=>{item.mesh.removeFromParent();item.mesh.geometry.dispose();item.mesh.material.dispose();item.edges.geometry.dispose();item.edges.material.dispose();});hatch.dispose();}
    };
  }
  // A failed lookup must clear the old comparison without hiding entered temperatures.
  function heatReference(panel,process,locale){
    const notice=panel?.querySelector('.heat-reference-error');
    try{
      const grade=document.getElementById('grade')?.value;
      const ranges=grade?getReco(profileOf(grade),process):{};
      notice?.remove();
      return ranges||{};
    }catch(error){
      if(panel&&!notice){
        const warning=document.createElement('p');
        warning.className='heat-reference-error';warning.setAttribute('role','status');
        warning.textContent=locale==='en'?'Reference ranges unavailable. Showing entered set points only.':
          '참고 범위를 불러오지 못해 입력한 설정값만 표시합니다.';
        panel.prepend(warning);
        console.warn('Equipment temperature reference unavailable',process,error?.name);
      }
      return {};
    }
  }
  /* Heat-map rows shared by every player. One row per input field, in zone order. read(field) returns the
     raw entry ('' = not entered); range(field) returns the reference [lo, hi] or null. Zones carry a group:
     "melt" (barrel, head, die, nozzle) or "tool" (mould, rolls, bath, cooling air); each group gets its own
     colour scale so a 40 °C mould does not compress the barrel colours. */
  function heatRows(zones,read,range){
    const rows=[],seen=new Set();
    for(const zone of zones){
      if(!zone.field||seen.has(zone.field))continue;seen.add(zone.field);
      const raw=String(read(zone.field)??'').trim(),value=raw===''?null:Number(raw),ref=range(zone.field)||null;
      const status=window.PHAEvidence?PHAEvidence.status(raw,ref||['-','-']):'unknown';
      rows.push({field:zone.field,group:zone.group||'melt',label:zone.label,value:Number.isFinite(value)?value:null,range:ref,status});
    }
    return rows;
  }
  function heatScale(rows){
    const numbers=rows.flatMap(row=>[row.value,...(row.range||[])]).filter(Number.isFinite);
    if(!numbers.length)return [150,200];
    const lo=Math.floor((Math.min(...numbers)-5)/10)*10,hi=Math.ceil((Math.max(...numbers)+5)/10)*10;
    return [lo,Math.max(hi,lo+20)];
  }
  function heatScales(rows){return {melt:heatScale(rows.filter(row=>row.group==='melt')),tool:heatScale(rows.filter(row=>row.group!=='melt'))};}
  // Overlay values per zone key: colour fraction on the zone's group scale and an outline when outside the reference.
  function heatValues(zones,rows,scales){
    const byField=Object.fromEntries(rows.map(row=>[row.field,row])),values={};
    for(const zone of zones){
      const row=byField[zone.field],[lo,hi]=scales[(zone.group||'melt')==='melt'?'melt':'tool'];
      values[zone.key]={t:row?.value==null?null:(row.value-lo)/(hi-lo),outline:row?.status==='warn'||row?.status==='crit'};
    }
    return values;
  }
  function heatStatusText(status,en){
    return status==='ok'?(en?'Within reference':'범위 안'):status==='empty'?(en?'Not entered':'미입력'):status==='unknown'?(en?'Unverified':'근거 미확인'):(en?'Outside reference':'범위 밖');
  }
  /* Zone list and colour-scale bars of a heat panel (.heat-zones / .heat-scale). With ``editable`` each row
     holds the set-point input itself (rigs whose tab has no process form). */
  function renderHeatPanel(panel,{rows,scales,colorOf,locale,scaleLabels,editable=false}){
    const en=locale==='en',esc=value=>String(value??'').replace(/[&<>"]/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[ch]);
    const groupOf=row=>row.group==='melt'?'melt':'tool',fraction=row=>{const [lo,hi]=scales[groupOf(row)];return (row.value-lo)/(hi-lo);};
    const bar=group=>'<b>'+esc(scaleLabels[group][en?1:0])+'</b><span>'+scales[group][0]+' °C</span><i style="background:'+heatGradient()+'"></i><span>'+scales[group][1]+' °C</span>';
    panel.querySelector('.heat-scale').innerHTML=[...new Set(rows.map(groupOf))].map(bar).join('');
    panel.querySelector('.heat-zones').innerHTML=rows.map(row=>{
      const label=row.label?row.label[en?1:0]:row.field,swatch=row.value==null?'is-missing':'',color=row.value==null?'':' style="background:'+colorOf(fraction(row))+'"';
      const range=row.range?(en?'Ref. ':'참고 ')+row.range[0]+'–'+row.range[1]+' °C':(en?'No reference':'참고 범위 없음');
      const value=editable?'<input type="number" inputmode="decimal" step="1" data-heat-field="'+esc(row.field)+'" value="'+(row.value??'')+'" aria-label="'+esc(label)+' (°C)">'
        :(row.value==null?(en?'—':'미입력'):row.value+' °C');
      return '<li class="heat-zone is-'+row.status+'"><i class="'+swatch+'"'+color+'></i><b>'+esc(label)+'</b><span>'+esc(row.fieldLabel||'')+'</span><strong>'+value+'</strong><small>'+range+' · '+heatStatusText(row.status,en)+'</small></li>';
    }).join('');
  }
  /* Swimlane chart of a teaching cycle: one row per actuator (meta.lanes), one bar per sub-step
     (meta.steps rows [start, end, ko, en, lane]) and the app stages (meta.stage_segments) on top.
     Neutral greys; the bars active at the playhead turn dark, so colour stays free for abnormal states
     (ISA-101). Pointer down/drag calls onSeek(time); keyboard users keep the player's range input. */
  const SVG_NS='http://www.w3.org/2000/svg';
  function createCycleChart(container,meta,{locale='ko',stageNames=[],onSeek}={}){
    const en=locale==='en',lanes=meta.lanes||[],steps=(meta.steps||[]).filter(row=>lanes.some(lane=>lane.key===row[4]));
    const duration=meta.cycle_seconds??meta.duration,labelW=en?104:84,right=12,stripH=18,laneH=24,axisH=20,plotBottom=stripH+lanes.length*laneH;
    const height=plotBottom+axisH;
    const name=(ko,english)=>en?english:ko;
    const node=(tag,attrs,parent,text)=>{const el=document.createElementNS(SVG_NS,tag);for(const key in attrs)el.setAttribute(key,attrs[key]);if(text!=null)el.textContent=text;parent?.appendChild(el);return el;};
    // Monospace estimate (Hangul a full em, Latin/digits about 0.6 em) to keep labels inside their bars.
    const fits=(text,width,size)=>[...text].reduce((sum,ch)=>sum+(ch.charCodeAt(0)>0x1100?size:size*.6),0)+8<=width;
    const span=(a,b)=>a.toFixed(2)+'–'+b.toFixed(2)+' s';
    let svg=null,heads=[],bars=[],stages=[],toX=()=>0,toTime=()=>0,dragging=false,last=null;
    function render(width){
      width=Math.max(280,Math.round(width||container.clientWidth||600));
      const plot=width-labelW-right;
      toX=time=>labelW+time/duration*plot;
      toTime=px=>Math.min(duration-.001,Math.max(0,(px-labelW)/plot*duration));
      container.textContent='';bars=[];stages=[];last=null;
      svg=node('svg',{class:'cycle-chart',width,height,viewBox:'0 0 '+width+' '+height,role:'img','aria-label':name('장비별 사이클 단계: ','Cycle by actuator: ')+lanes.map(lane=>name(lane.ko,lane.en)).join(', ')},container);
      node('desc',{},svg,steps.map(row=>name(row[2],row[3])+' '+span(row[0],row[1])).join('; '));
      // Labels sit in their own layer above the playhead so it never hides the active step's name.
      const labels=node('g',{class:'cycle-labels'});
      for(const [a,b,stage] of meta.stage_segments||[]){
        const w=toX(b)-toX(a),rect=node('rect',{class:'cycle-stage',x:toX(a),y:0,width:Math.max(1,w-1),height:stripH-4},svg);
        node('title',{},rect,String(stage+1).padStart(2,'0')+' · '+(stageNames[stage]||'')+' '+span(a,b));
        const label=String(stage+1).padStart(2,'0');
        const text=fits(label,w,10)?node('text',{class:'cycle-stage-label',x:toX(a)+w/2,y:stripH-8,'text-anchor':'middle'},labels,label):null;
        stages.push({a,b,rect,text});
      }
      node('text',{class:'cycle-lane',x:labelW-8,y:stripH-8,'text-anchor':'end'},svg,name('단계','Stage'));
      lanes.forEach((lane,i)=>{
        const y=stripH+i*laneH;
        node('line',{class:'cycle-grid',x1:0,x2:width,y1:y+laneH,y2:y+laneH},svg);
        node('text',{class:'cycle-lane',x:labelW-8,y:y+laneH/2+4,'text-anchor':'end'},svg,name(lane.ko,lane.en));
      });
      // Long bars first so short events (V/P transfer) stay visible on top of the bar they interrupt.
      for(const row of [...steps].sort((p,q)=>(q[1]-q[0])-(p[1]-p[0]))){
        const [a,b,ko,english,laneKey]=row,y=stripH+lanes.findIndex(lane=>lane.key===laneKey)*laneH;
        const x=toX(a),w=Math.max(2,toX(b)-x),label=name(ko,english).replace(/ \(.*\)$/,'');
        const rect=node('rect',{class:'cycle-bar',x,y:y+5,width:w,height:laneH-10},svg);
        node('title',{},rect,name(ko,english)+' '+span(a,b));
        const text=fits(label,w,10)?node('text',{class:'cycle-bar-label',x:x+4,y:y+laneH/2+3.5},labels,label):null;
        bars.push({a,b,rect,text});
      }
      for(let s=0;s<=duration+1e-9;s+=plot<420?4:2){
        node('line',{class:'cycle-tick',x1:toX(s),x2:toX(s),y1:plotBottom,y2:plotBottom+4},svg);
        node('text',{class:'cycle-axis',x:toX(s),y:plotBottom+15,'text-anchor':'middle'},svg,String(s));
      }
      // A light halo keeps the playhead visible where it crosses a dark (active) bar.
      heads=['cycle-head-halo','cycle-head'].map(cls=>node('line',{class:cls,x1:labelW,x2:labelW,y1:0,y2:plotBottom},svg));
      svg.appendChild(labels);
      if(onSeek){
        const seekAt=event=>{const box=svg.getBoundingClientRect();onSeek(toTime((event.clientX-box.left)*width/box.width));};
        svg.addEventListener('pointerdown',event=>{dragging=true;svg.setPointerCapture(event.pointerId);seekAt(event);});
        svg.addEventListener('pointermove',event=>{if(dragging)seekAt(event);});
        for(const type of ['pointerup','pointercancel'])svg.addEventListener(type,()=>{dragging=false;});
      }
    }
    function setTime(time){
      if(!heads.length||time===last)return;
      last=time;const x=toX(time);for(const line of heads){line.setAttribute('x1',x);line.setAttribute('x2',x);}
      for(const item of [...bars,...stages]){const now=time>=item.a&&time<item.b;item.rect.classList.toggle('is-now',now);item.text?.classList.toggle('is-now',now);}
    }
    return {render,setTime,dispose(){container.textContent='';svg=null;heads=[];bars=[];stages=[];}};
  }
  window.PHAMachineViewer={createStage,prepareModel,settle,show,groupClips,fitFrame,aim,zoomOf,mountView,cameraHint,watch,disposeModel,createGovernor,warm,createHeatOverlay,heatGradient,heatReference,heatRows,heatScales,heatValues,renderHeatPanel,createCycleChart};
})();
