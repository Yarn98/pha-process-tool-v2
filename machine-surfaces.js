/* Real-world look of the 3D equipment (window.PHAMachineSurfaces): the factory hall around the machine, surface
   detail for every material class, the epoxy floor and the final image pass. Assets come from
   assets/equipment/studio/ (scripts/create_surface_textures.py and scripts/create_studio_assets.py).
   The rigs carry no texture coordinates: detail is projected in object space (triplanar), so a turning roll carries
   its own grinding marks. machine-viewer.js owns the stage and decides which quality level is affordable. */
(function(){
  'use strict';
  const BASE='./assets/equipment/studio/',VERSION='?v=41';
  const DETAIL=['paint','ground','brushed','cast','rubber'];
  /* Material class by name prefix of the Blender palette (pha_blender_kit.palette). tile: metres per texture repeat;
     tone/rough/bump: strength of the height map in colour, roughness and normal; stain: oil and handling dirt;
     dust: pale dust on upward faces; wear: bare edges. */
  const CLASSES=[
    [/^Paint \/ light/,{map:'paint',tile:.20,tone:.10,rough:.22,bump:.34,stain:.20,dust:.16,wear:.55}],
    [/^Paint \/ forest/,{map:'paint',tile:.20,tone:.16,rough:.24,bump:.38,stain:.26,dust:.20,wear:.75}],
    [/^Paint \/ /,{map:'paint',tile:.16,tone:.22,rough:.26,bump:.50,stain:.22,dust:.34,wear:.80}],
    [/^Steel \/ hard chrome/,{map:'ground',tile:.30,tone:.03,rough:.10,bump:.05,stain:.05,dust:0,wear:0}],
    [/^Steel \/ blackened/,{map:'ground',tile:.14,tone:.18,rough:.28,bump:.30,stain:.30,dust:.18,wear:.60}],
    [/^Steel \/ brushed/,{map:'brushed',tile:.30,tone:.07,rough:.16,bump:.14,stain:.16,dust:.10,wear:0}],
    [/^Steel \/ /,{map:'ground',tile:.16,tone:.10,rough:.20,bump:.18,stain:.24,dust:.08,wear:0}],
    [/^Cast iron/,{map:'cast',tile:.14,tone:.24,rough:.24,bump:.80,stain:.34,dust:.24,wear:.5}],
    [/^Heater band/,{map:'brushed',tile:.16,tone:.24,rough:.26,bump:.22,stain:.40,dust:.10,wear:0}],
    [/^(Brass|Copper)/,{map:'ground',tile:.10,tone:.16,rough:.24,bump:.18,stain:.34,dust:.06,wear:0}],
    [/^(Rubber|Cable|Hose|Plastic)/,{map:'rubber',tile:.09,tone:.14,rough:.16,bump:.36,stain:.12,dust:.22,wear:0}],
    [/^Section cut/,{map:'ground',tile:.10,tone:.16,rough:.18,bump:.20,stain:.06,dust:0,wear:0}],
    [/^Carton/,{map:'paint',tile:.26,tone:.12,rough:.12,bump:.30,stain:.18,dust:.10,wear:0}],
    [/^Timber/,{map:'brushed',tile:.34,tone:.34,rough:.16,bump:.45,stain:.30,dust:.12,wear:0}],
    [/^(Label|Button|Floor)/,{map:'paint',tile:.20,tone:.10,rough:.20,bump:.20,stain:.24,dust:.10,wear:.35}],
    [/^Polymer/,{map:'paint',tile:.12,tone:.02,rough:.05,bump:.07,stain:0,dust:0,wear:0}]
  ];
  const classOf=name=>CLASSES.find(([pattern])=>pattern.test(name||''))?.[1]||null;

  async function bitmap(file,flipY=true){
    const response=await fetch(BASE+file+VERSION);
    if(!response.ok)throw new Error('Studio asset missing: '+file);
    return createImageBitmap(await response.blob(),{imageOrientation:flipY?'flipY':'none',premultiplyAlpha:'none',colorSpaceConversion:'none'});
  }
  // The rendered hall radiance is stored as log2 in eight bits per channel; half floats feed the reflection filter.
  function radiance(THREE,image,meta){
    const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
    const context=canvas.getContext('2d',{willReadFrequently:true});context.drawImage(image,0,0);
    const source=context.getImageData(0,0,image.width,image.height).data,data=new Uint16Array(source.length);
    const table=Uint16Array.from({length:256},(_,i)=>THREE.DataUtils.toHalfFloat(i?2**(i/255*meta.log_range+meta.log_min):0)),one=THREE.DataUtils.toHalfFloat(1);
    for(let i=0;i<data.length;i+=4){data[i]=table[source[i]];data[i+1]=table[source[i+1]];data[i+2]=table[source[i+2]];data[i+3]=one;}
    const texture=new THREE.DataTexture(data,image.width,image.height,THREE.RGBAFormat,THREE.HalfFloatType);
    texture.mapping=THREE.EquirectangularReflectionMapping;texture.minFilter=texture.magFilter=THREE.LinearFilter;texture.colorSpace=THREE.LinearSRGBColorSpace;texture.needsUpdate=true;
    return texture;
  }
  let studio=null;
  // Shared by every stage on the page; a failed load is retried by the next stage.
  function load(THREE){
    studio||=(async()=>{
      const tile=(image,srgb=false)=>{
        const texture=new THREE.Texture(image);texture.flipY=false;texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.anisotropy=8;
        texture.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;texture.needsUpdate=true;return texture;
      };
      const [meta,light,backdrop,grime,floorColor,floorDetail,decals,...details]=await Promise.all([
        fetch(BASE+'studio.json'+VERSION).then(response=>{if(!response.ok)throw new Error('Studio metadata missing');return response.json();}),
        bitmap('hall-light.webp'),bitmap('hall-backdrop.webp'),bitmap('surface-grime.webp'),bitmap('floor-color.webp'),bitmap('floor-detail.webp'),bitmap('decals.webp',false),
        ...DETAIL.map(key=>bitmap('surface-'+key+'.webp'))]);
      const hall=new THREE.Texture(backdrop);
      Object.assign(hall,{flipY:false,colorSpace:THREE.SRGBColorSpace,generateMipmaps:false,minFilter:THREE.LinearFilter,wrapS:THREE.RepeatWrapping,needsUpdate:true});
      const labels=tile(decals,true);labels.wrapS=labels.wrapT=THREE.ClampToEdgeWrapping;
      return {meta,light:radiance(THREE,light,meta),hall,grime:tile(grime),floorColor:tile(floorColor,true),floorDetail:tile(floorDetail),labels,
        detail:Object.fromEntries(DETAIL.map((key,i)=>[key,tile(details[i])]))};
    })().catch(error=>{studio=null;throw error;});
    return studio;
  }

  /* The hall panorama projected from its eye point on the coarse hall shape (walls, roof, racks, silos, parked
     lines), so the surroundings keep their straight lines and parallax while the camera orbits. Alpha 0 marks it as
     display-referred: the final pass leaves its tones alone. */
  function createHall(THREE,assets){
    const {eye_m:eye,room:{half_x:x,half_z:z,eaves,ridge},boxes}=assets.meta,position=[],solid=[];
    const quad=(a,b,c,d,flag)=>{position.push(...a,...b,...c,...a,...c,...d);for(let i=0;i<6;i++)solid.push(flag);};
    // Room faces look inwards; the floor lies just under the detailed floor near the machine.
    quad([-x,-.02,-z],[-x,-.02,z],[x,-.02,z],[x,-.02,-z],0);
    quad([-x,-.02,-z],[x,-.02,-z],[x,eaves,-z],[-x,eaves,-z],0);quad([x,-.02,z],[-x,-.02,z],[-x,eaves,z],[x,eaves,z],0);
    quad([-x,eaves,-z],[x,eaves,-z],[x,ridge,0],[-x,ridge,0],0);quad([x,eaves,z],[-x,eaves,z],[-x,ridge,0],[x,ridge,0],0);
    for(const s of [-1,1]){
      const [f,b]=[s*z,-s*z];quad([s*x,-.02,b],[s*x,-.02,f],[s*x,eaves,f],[s*x,eaves,b],0);
      position.push(s*x,eaves,b,s*x,eaves,f,s*x,ridge,0);solid.push(0,0,0);
    }
    for(const [cx,cy,cz,sx,sy,sz] of boxes){
      const box=new THREE.BoxGeometry(sx,sy,sz).toNonIndexed().translate(cx,cy,cz);
      position.push(...box.attributes.position.array);for(let i=0;i<box.attributes.position.count;i++)solid.push(1);box.dispose();
    }
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(position,3));geometry.setAttribute('solid',new THREE.Float32BufferAttribute(solid,1));
    const material=new THREE.ShaderMaterial({
      uniforms:{hall:{value:assets.hall},gain:{value:1},eye:{value:new THREE.Vector3(...eye)},near:{value:0},coverage:{value:0}},side:THREE.FrontSide,toneMapped:false,blending:THREE.NoBlending,
      vertexShader:'attribute float solid;uniform vec3 eye;varying vec3 vRay;varying float vSolid,vDepth;void main(){vRay=position-eye;vSolid=solid;vec4 p=modelViewMatrix*vec4(position,1.);vDepth=-p.z;gl_Position=projectionMatrix*p;}',
      // Racks between the camera and the machine are left out: the visitor looks past them.
      fragmentShader:`uniform sampler2D hall;uniform float gain,near,coverage;varying vec3 vRay;varying float vSolid,vDepth;
        void main(){if(vSolid>.5&&vDepth<near)discard;vec3 d=normalize(vRay);vec2 uv=vec2(atan(d.z,d.x)*.15915494+.5,asin(clamp(d.y,-1.,1.))*.31830989+.5);
        gl_FragColor=vec4(textureLod(hall,uv,0.).rgb*gain,coverage);
        #include <colorspace_fragment>
        }`
    });
    const mesh=new THREE.Mesh(geometry,material);mesh.name='PHAStageHall';mesh.frustumCulled=false;mesh.renderOrder=-20;
    mesh.onBeforeRender=(renderer,scene,camera)=>{
      // Drawn straight to the page there is no final pass, and a see-through canvas would let the page shine in.
      material.uniforms.coverage.value=renderer.getRenderTarget()?0:1;
      material.uniforms.near.value=.75*Math.hypot(camera.position.x-mesh.position.x,camera.position.z-mesh.position.z);
    };
    return mesh;
  }

  /* Epoxy floor near the machine. It fades into the panorama's own floor, receives the key shadow and darkens where
     the machine stands close above it (contactShadow). */
  function createFloor(THREE,assets){
    const uniforms={phaDetail:{value:assets.floorDetail},phaContact:{value:null},phaBox:{value:new THREE.Vector4(0,0,1,1)},phaFade:{value:new THREE.Vector2(5,9)}};
    const material=new THREE.MeshStandardMaterial({map:assets.floorColor,color:0xf2f0ec,roughness:1,metalness:0,transparent:true});
    material.onBeforeCompile=shader=>{
      Object.assign(shader.uniforms,uniforms);
      shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vPhaWorld;')
        .replace('#include <uv_vertex>','vPhaWorld=(modelMatrix*vec4(position,1.)).xyz;\nvMapUv=vPhaWorld.xz*.25+vec2(.37,.21);');
      shader.fragmentShader=shader.fragmentShader.replace('#include <common>',`#include <common>
        varying vec3 vPhaWorld;uniform sampler2D phaDetail,phaContact;uniform vec4 phaBox;uniform vec2 phaFade;uniform mat3 normalMatrix;vec3 phaFloor;`)
        .replace('#include <color_fragment>',`#include <color_fragment>
        phaFloor=texture2D(phaDetail,vMapUv).xyz;
        vec2 phaAway=max(abs(vPhaWorld.xz-phaBox.xy)-phaBox.zw,0.);
        diffuseColor.a*=1.-smoothstep(phaFade.x,phaFade.y,length(phaAway));
        vec2 phaUv=(vPhaWorld.xz-phaBox.xy)/(phaBox.zw*2.+1.6)+.5;
        float phaNear=(phaUv.x>0.&&phaUv.x<1.&&phaUv.y>0.&&phaUv.y<1.)?texture2D(phaContact,phaUv).r:0.;
        diffuseColor.rgb*=1.-.80*phaNear;`)
        .replace('#include <roughnessmap_fragment>','float roughnessFactor=clamp(phaFloor.r+phaNear*.3,.08,1.);')
        .replace('#include <normal_fragment_maps>','normal=normalize(normal+normalMatrix*vec3(phaFloor.g-.5,0.,phaFloor.b-.5)*.55);');
    };
    material.customProgramCacheKey=()=>'pha-floor';
    const mesh=new THREE.Mesh(new THREE.PlaneGeometry(1,1),material);
    mesh.rotation.x=-Math.PI/2;mesh.receiveShadow=true;mesh.renderOrder=-10;mesh.name='PHAStageGround';
    mesh.userData.uniforms=uniforms;
    return mesh;
  }
  // Soft occlusion under the machine: its underside height, seen from below once per model, blurred in three passes.
  function contactShadow(THREE,renderer,root,center,half){
    const size=512,reach=.42,make=()=>new THREE.WebGLRenderTarget(size,size,{type:THREE.HalfFloatType,depthBuffer:true});
    const [a,b]=[make(),make()],scene=new THREE.Scene(),hidden=[];
    const w=half.x+.8,h=half.y+.8,camera=new THREE.OrthographicCamera(-w,w,h,-h,0,reach);
    camera.position.set(center.x,-.001,center.z);camera.up.set(0,0,1);camera.lookAt(center.x,1,center.z);camera.updateMatrixWorld(true);
    const depth=new THREE.ShaderMaterial({side:THREE.DoubleSide,vertexShader:'varying float vY;void main(){vec4 w=modelMatrix*vec4(position,1.);vY=w.y;gl_Position=projectionMatrix*viewMatrix*w;}',
      fragmentShader:'varying float vY;void main(){float k=clamp(1.-vY/'+reach.toFixed(2)+',0.,1.);gl_FragColor=vec4(vec3(k*k),1.);}'});
    root.traverse(node=>{if(node.isMesh&&node.visible&&(node.material.transparent||/^(Floor|PHAHeat|Decal)/.test(node.material.name||node.name))){hidden.push(node);node.visible=false;}});
    const parent=root.parent,previous=renderer.getRenderTarget(),clear=renderer.getClearColor(new THREE.Color()),alpha=renderer.getClearAlpha();
    scene.overrideMaterial=depth;scene.add(root);
    renderer.setClearColor(0,1);renderer.setRenderTarget(a);renderer.clear();renderer.render(scene,camera);
    hidden.forEach(node=>{node.visible=true;});if(parent)parent.add(root);else scene.remove(root);
    const blur=new THREE.ShaderMaterial({uniforms:{map:{value:null},step:{value:new THREE.Vector2()}},depthTest:false,depthWrite:false,
      vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}',
      fragmentShader:'varying vec2 vUv;uniform sampler2D map;uniform vec2 step;void main(){float s=0.,n=0.;for(int i=-8;i<=8;i++){float g=exp(-float(i*i)/28.);s+=g*texture2D(map,vUv+step*float(i)).r;n+=g;}gl_FragColor=vec4(vec3(s/n),1.);}'});
    const quad=new THREE.Mesh(new THREE.PlaneGeometry(2,2),blur);quad.frustumCulled=false;const pass=new THREE.Scene();pass.add(quad);
    let [from,to]=[a,b];
    for(const metres of [.018,.032,.012])for(const axis of [0,1]){
      blur.uniforms.map.value=from.texture;blur.uniforms.step.value.set(axis?0:metres/(w*2),axis?metres/(h*2):0);
      renderer.setRenderTarget(to);renderer.render(pass,camera);[from,to]=[to,from];
    }
    renderer.setRenderTarget(previous);renderer.setClearColor(clear,alpha);
    to.dispose();depth.dispose();blur.dispose();quad.geometry.dispose();
    return from;
  }

  const VERTEX=`#include <begin_vertex>
    #if defined(PHA_FX)&&!defined(USE_INSTANCING)
    {
      // The displaced normal comes from two neighbours that follow the same displacement.
      mat4 phaSpace=mat4(1.);
      #ifndef PHA_FX_LOCAL
      phaSpace=modelMatrix;
      #endif
      vec3 phaP=(phaSpace*vec4(transformed,1.)).xyz,phaN=normalize(mat3(phaSpace)*normal);
      vec3 phaT=normalize(cross(phaN,abs(phaN.y)<.9?vec3(0.,1.,0.):vec3(1.,0.,0.))),phaQ=phaP+phaT*.0015,phaR=phaP+cross(phaN,phaT)*.0015;
      phaFx(phaP,phaN);phaFx(phaQ,phaN);phaFx(phaR,phaN);
      vec3 phaM=cross(phaQ-phaP,phaR-phaP);phaM*=sign(dot(phaM,phaN))/max(length(phaM),1e-9);
      mat4 phaBack=inverse(phaSpace);transformed=(phaBack*vec4(phaP,1.)).xyz;
      #ifndef FLAT_SHADED
      vNormal=normalize(normalMatrix*(mat3(phaBack)*phaM));
      #endif
    }
    #endif
    vPhaPos=transformed;vPhaNormal=normal;
    #ifdef USE_INSTANCING
    vPhaPos=(instanceMatrix*vec4(transformed,1.)).xyz;vPhaNormal=normalize(mat3(instanceMatrix)*normal);
    #endif
    vPhaWorld=(modelMatrix*vec4(vPhaPos,1.)).xyz;vPhaUp=normalize(mat3(modelMatrix)*vPhaNormal).y;`;
  const COLOR=`#include <color_fragment>
    vec3 phaBump=vec3(0.);float phaTone=.5,phaStain=0.,phaDustAmount=0.,phaWearAmount=0.;
    if(phaOn>.5){
      vec3 n=normalize(vPhaNormal),w=pow(abs(n),vec3(5.));w/=w.x+w.y+w.z;
      vec3 p=vPhaPos*phaA.x,q=vPhaPos*.62;
      vec3 a=texture2D(phaMap,p.zy).xyz,b=texture2D(phaMap,p.xz).xyz,c=texture2D(phaMap,p.xy).xyz;
      phaTone=a.x*w.x+b.x*w.y+c.x*w.z;
      phaBump=(vec3(0.,a.z-.5,a.y-.5)*w.x+vec3(b.y-.5,0.,b.z-.5)*w.y+vec3(c.y-.5,c.z-.5,0.)*w.z)*2.;
      vec3 g=texture2D(phaGrime,q.zy).xyz*w.x+texture2D(phaGrime,q.xz).xyz*w.y+texture2D(phaGrime,q.xy).xyz*w.z;
      vec3 fine=texture2D(phaGrime,q.zy*3.7).xyz*w.x+texture2D(phaGrime,q.xz*3.7).xyz*w.y+texture2D(phaGrime,q.xy*3.7).xyz*w.z;
      // Splash and scuffs gather near the floor; vertical runs only on standing faces.
      float low=1.-smoothstep(.02,.55,vPhaWorld.y);
      phaStain=clamp(g.x*.55+fine.x*.35+g.z*(1.-abs(vPhaUp))*.35+low*(.25+fine.x*.9),0.,1.)*phaB.x;
      phaDustAmount=smoothstep(.72,.97,vPhaUp)*(.45+.55*g.x+.8*fine.y)*phaB.y;
      // Curvature from screen derivatives finds rounded edges; paint is rubbed off where dirt noise is high.
      vec3 dn=fwidth(n),dp=fwidth(vPhaPos);float px=length(dp),curve=length(dn)/max(px,1e-6);
      phaWearAmount=smoothstep(90.,320.,curve)*(1.-smoothstep(.0025,.007,px))*smoothstep(.34,.62,fine.x*.7+g.x*.3+fine.y*.2)*phaB.z;
      diffuseColor.rgb*=1.+(phaTone-.5)*phaA.y*2.;
      diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.40,.35,.28)+vec3(.010,.008,.006),phaStain);
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.43,.41,.37),phaDustAmount);
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.44,.45,.45),phaWearAmount);
    }`;
  const FINISH=`#include <metalnessmap_fragment>
    if(phaOn>.5){
      roughnessFactor=clamp(roughnessFactor+(phaTone-.5)*phaA.z*2.+phaStain*.30+phaDustAmount*.5,.045,1.);
      roughnessFactor=mix(roughnessFactor,.38,phaWearAmount);metalnessFactor=mix(metalnessFactor*(1.-phaDustAmount),1.,phaWearAmount);
    }`;
  const NORMAL='#include <normal_fragment_maps>\n    if(phaOn>.5)normal=normalize(normal+normalMatrix*phaBump*phaA.w);\n';
  const lit={value:1};                                   // shared by every dressed material: 0 skips the detail fetches
  function patch(shader,material){
    const data=material.userData.pha;
    Object.assign(shader.uniforms,data.uniforms,data.fx?.uniforms||{});
    const vary='varying vec3 vPhaPos,vPhaNormal,vPhaWorld;varying float vPhaUp;';
    shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\n'+vary+(data.fx?'\n#define PHA_FX\n'+(data.fx.local?'#define PHA_FX_LOCAL\n':'')+data.fx.vertex:''))
      .replace('#include <begin_vertex>',VERTEX);
    shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\n'+vary+'\nuniform sampler2D phaMap,phaGrime;uniform vec4 phaA;uniform vec3 phaB;uniform float phaOn;uniform mat3 normalMatrix;'+(data.fx?.fragmentHead||''))
      .replace('#include <color_fragment>',COLOR+(data.fx?.fragment||'')).replace('#include <metalnessmap_fragment>',FINISH).replace('#include <normal_fragment_maps>',NORMAL+(data.fx?.normal||''));
  }
  /* Attach surface detail, labels and the live HMI screen to a loaded rig. Returns the display that the player
     may redraw (null when the rig has none). */
  function dress(THREE,root,assets){
    const seen=new Set();let display=null;
    root.traverse(node=>{
      if(!node.isMesh)return;
      for(const material of Array.isArray(node.material)?node.material:[node.material]){
        if(seen.has(material))continue;seen.add(material);
        if(/^Decal/.test(material.name)){
          Object.assign(material,{map:assets.labels,transparent:true,alphaTest:.35,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2,needsUpdate:true});
          material.color.set(0xffffff);continue;
        }
        if(/^Display \/ HMI live/.test(material.name)){display||=createDisplay(THREE);display.attach(material);continue;}
        if(/guard window/.test(material.name)){            // clear sheet: hardly any veil, only the bright reflections stay
          Object.assign(material,{opacity:.03,side:THREE.FrontSide,depthWrite:false,envMapIntensity:3,needsUpdate:true});
          material.color.set(0x9fb4b2);continue;
        }
        const look=classOf(material.name);if(!look)continue;
        dressMaterial(THREE,material,look,assets);
      }
    });
    root.traverse(node=>{if(node.isMesh&&/^Decal/.test(node.material.name||'')){node.castShadow=false;}});
    return display;
  }
  function dressMaterial(THREE,material,look,assets){
    material.userData.pha={uniforms:{phaMap:{value:assets.detail[look.map]},phaGrime:{value:assets.grime},phaOn:lit,
      phaA:{value:new THREE.Vector4(1/look.tile,look.tone,look.rough,look.bump)},phaB:{value:new THREE.Vector3(look.stain,look.dust,look.wear)}},fx:null};
    material.onBeforeCompile=shader=>patch(shader,material);
    material.customProgramCacheKey=()=>'pha-surface:'+(material.userData.pha.fx?.key||'');
    material.needsUpdate=true;
  }
  /* A private copy of a product material that shows a defect (equipment-trouble-fx.js). fx: {key, uniforms, local,
     vertex (GLSL declaring void phaFx(inout vec3 point,vec3 normal), in world space or, with local, object space),
     fragmentHead, fragment (after the colour), normal (after the normal map)}. */
  function withEffect(material,fx){
    const copy=material.clone(),source=material.userData.pha;
    copy.userData.pha={uniforms:source?.uniforms||{phaOn:{value:0},phaMap:{value:null},phaGrime:{value:null},phaA:{value:[1,0,0,0]},phaB:{value:[0,0,0]}},fx};
    copy.onBeforeCompile=shader=>patch(shader,copy);copy.customProgramCacheKey=()=>'pha-surface:'+fx.key;copy.needsUpdate=true;
    return copy;
  }

  /* Operator display: a canvas drawn like a line HMI. render({title,status,tone,rows,trend}) is called by the
     players only when its content changes. */
  function createDisplay(THREE){
    const canvas=document.createElement('canvas');canvas.width=640;canvas.height=400;
    const g=canvas.getContext('2d'),texture=new THREE.CanvasTexture(canvas);texture.flipY=false;texture.colorSpace=THREE.SRGBColorSpace;texture.anisotropy=8;
    let key='';
    const TONES={ok:'#3FA36B',warn:'#E0A21B',crit:'#D2453A'},face='"Malgun Gothic","Noto Sans KR",sans-serif';
    function render(view){
      const next=JSON.stringify(view);if(next===key)return false;key=next;
      const tone=TONES[view.tone]||TONES.ok;
      g.fillStyle='#0E1A1E';g.fillRect(0,0,640,400);g.fillStyle='#16282E';g.fillRect(0,0,640,54);
      g.fillStyle='#E8F0EE';g.font='600 25px '+face;g.textBaseline='middle';g.textAlign='left';g.fillText(view.title,18,28);
      g.fillStyle=tone;g.fillRect(430,11,196,33);g.fillStyle='#0E1A1E';g.font='700 19px '+face;g.textAlign='center';g.fillText(view.status,528,28);
      const rows=view.rows||[],height=Math.min(44,228/Math.max(1,rows.length));
      rows.forEach((row,i)=>{
        const y=70+i*height;g.fillStyle=i%2?'#13232A':'#182C33';g.fillRect(14,y,300,height-5);
        g.textAlign='left';g.font='500 18px '+face;g.fillStyle='#A9BFC0';g.fillText(row[0],24,y+height/2-2);
        g.textAlign='right';g.font='700 19px Consolas,'+face;g.fillStyle=TONES[row[2]]||'#EAF3F1';g.fillText(row[1],304,y+height/2-2);
      });
      g.strokeStyle='#29424A';g.lineWidth=1;g.strokeRect(330.5,70.5,296,224);
      for(let i=1;i<5;i++){g.beginPath();g.moveTo(330,70+i*45);g.lineTo(626,70+i*45);g.stroke();}
      const trend=view.trend||[];
      if(trend.length>1){g.strokeStyle=tone;g.lineWidth=3.5;g.beginPath();trend.forEach((v,i)=>g[i?'lineTo':'moveTo'](334+i/(trend.length-1)*288,288-Math.min(1,Math.max(0,v))*210));g.stroke();}
      ['MAIN','TEMP','TREND','ALARM','SET'].forEach((label,i)=>{
        const on=view.tone==='crit'?i===3:i===(view.page??2);
        g.fillStyle=on?tone:'#1D343C';g.fillRect(14+i*123,318,115,60);g.fillStyle=on?'#0E1A1E':'#BBD0CF';g.font='700 18px '+face;g.textAlign='center';g.fillText(label,71+i*123,349);
      });
      texture.needsUpdate=true;return true;
    }
    render({title:'PHA LINE',status:'READY',tone:'ok',rows:[],trend:[],page:0});
    return {render,texture,attach(material){
      material.color.set(0x0b0f10);material.emissive.set(0xffffff);material.emissiveMap=texture;material.emissiveIntensity=.95;material.roughness=.12;material.metalness=0;material.needsUpdate=true;
    }};
  }

  /* Final image: scene in linear light with four samples, ambient occlusion from its depth, then the film curve.
     Display-referred pixels (alpha 0, the hall) keep their tones. */
  function createFinish(THREE,renderer){
    const depth=new THREE.DepthTexture(1,1);depth.type=THREE.UnsignedIntType;
    const color=new THREE.WebGLRenderTarget(1,1,{type:THREE.HalfFloatType,samples:4,depthTexture:depth});
    const half=()=>new THREE.WebGLRenderTarget(1,1,{type:THREE.UnsignedByteType,depthBuffer:false}),shade=half(),soft=half();
    const vertexShader='varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
    const pass=(uniforms,fragmentShader,toneMapped=false)=>new THREE.ShaderMaterial({uniforms,vertexShader,fragmentShader,depthTest:false,depthWrite:false,toneMapped});
    const inverse=new THREE.Matrix4(),texel=new THREE.Vector2(),shared={tDepth:{value:depth},inverseProjection:{value:inverse},texel:{value:texel}};
    const head='varying vec2 vUv;uniform sampler2D tDepth;uniform mat4 inverseProjection;uniform vec2 texel;vec3 at(vec2 uv){float d=texture2D(tDepth,uv).x;vec4 p=inverseProjection*vec4(uv*2.-1.,d*2.-1.,1.);return p.xyz/p.w;}';
    const occlusion=pass({...shared,scale:{value:1},reach:{value:.2}},head+`
      uniform float scale,reach;
      void main(){
        float d=texture2D(tDepth,vUv).x;if(d>=.99999){gl_FragColor=vec4(1.);return;}
        vec3 p=at(vUv),r=at(vUv+vec2(texel.x,0.)),l=at(vUv-vec2(texel.x,0.)),u=at(vUv+vec2(0.,texel.y)),b=at(vUv-vec2(0.,texel.y));
        vec3 dx=abs(r.z-p.z)<abs(l.z-p.z)?r-p:p-l,dy=abs(u.z-p.z)<abs(b.z-p.z)?u-p:p-b,n=normalize(cross(dx,dy));
        float turn=6.2831853*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),sum=0.;
        for(int i=0;i<14;i++){
          float k=(float(i)+.5)/14.,angle=turn+float(i)*2.3999632,rad=reach*k;
          vec2 uv=vUv+vec2(cos(angle),sin(angle)*texel.y/texel.x)*rad*scale/-p.z;
          vec3 v=at(uv)-p;float len=dot(v,v);
          sum+=max(0.,dot(v,n)-.0022*-p.z)/(len+.0012)*smoothstep(reach*reach*2.6,0.,len)*rad;
        }
        gl_FragColor=vec4(vec3(clamp(1.-sum*.30,0.,1.)),1.);
      }`);
    const smooth=pass({...shared,map:{value:null},axis:{value:new THREE.Vector2()}},head+`
      uniform sampler2D map;uniform vec2 axis;
      void main(){float z=at(vUv).z,s=0.,n=0.;for(int i=-4;i<=4;i++){vec2 uv=vUv+axis*float(i);float w=exp(-float(i*i)/9.)*exp(-abs(at(uv).z-z)*(26./max(1.,-z*.35)));s+=w*texture2D(map,uv).r;n+=w;}gl_FragColor=vec4(vec3(s/max(n,1e-4)),1.);}`);
    const develop=pass({tColor:{value:color.texture},tShade:{value:shade.texture}},`varying vec2 vUv;uniform sampler2D tColor,tShade;
      void main(){
        vec4 c=texture2D(tColor,vUv);float ao=texture2D(tShade,vUv).r;vec3 lin=c.rgb*mix(vec3(1.),mix(vec3(ao*ao*.7,ao*ao*.72,ao*ao*.76)+.28*ao,vec3(1.),smoothstep(.5,6.,max(c.r,max(c.g,c.b)))),c.a);
        gl_FragColor=vec4(lin,1.);
        #if defined( TONE_MAPPING )
          gl_FragColor.rgb=mix(lin,toneMapping(lin),clamp(c.a,0.,1.));
        #endif
        vec2 e=vUv-.5;gl_FragColor.rgb*=1.-dot(e,e)*.34;
        #include <colorspace_fragment>
        gl_FragColor.rgb+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)*.011;
      }`,true);
    const quad=new THREE.Mesh(new THREE.PlaneGeometry(2,2),develop),stage=new THREE.Scene(),flat=new THREE.Camera(),size=new THREE.Vector2();
    quad.frustumCulled=false;stage.add(quad);
    const run=(material,target)=>{quad.material=material;renderer.setRenderTarget(target);renderer.render(stage,flat);};
    return {
      render(scene,camera,distance){
        renderer.getDrawingBufferSize(size);
        if(color.width!==size.x||color.height!==size.y){
          color.setSize(size.x,size.y);const w=Math.max(1,Math.round(size.x*.6)),h=Math.max(1,Math.round(size.y*.6));shade.setSize(w,h);soft.setSize(w,h);texel.set(1/w,1/h);
        }
        renderer.setRenderTarget(color);renderer.render(scene,camera);
        inverse.copy(camera.projectionMatrixInverse);
        // Projected size of one metre at unit distance, in texture widths.
        occlusion.uniforms.scale.value=camera.projectionMatrix.elements[0]*.5;
        occlusion.uniforms.reach.value=Math.min(.30,Math.max(.035,distance*.026));
        const auto=renderer.shadowMap.autoUpdate;renderer.shadowMap.autoUpdate=false;
        run(occlusion,shade);
        smooth.uniforms.map.value=shade.texture;smooth.uniforms.axis.value.set(texel.x*1.25,0);run(smooth,soft);
        smooth.uniforms.map.value=soft.texture;smooth.uniforms.axis.value.set(0,texel.y*1.25);run(smooth,shade);
        run(develop,null);renderer.shadowMap.autoUpdate=auto;
      },
      dispose(){[color,shade,soft,depth,occlusion,smooth,develop,quad.geometry].forEach(item=>item.dispose());}
    };
  }
  /* One film look at every quality level. The AgX curve is flat by design; a print contrast like Blender's "Medium
     High Contrast" look follows it. */
  function film(THREE){
    const chunk=THREE.ShaderChunk,plain='vec3 CustomToneMapping( vec3 color ) { return color; }';
    if(chunk.tonemapping_pars_fragment.includes(plain))chunk.tonemapping_pars_fragment=chunk.tonemapping_pars_fragment.replace(plain,`vec3 CustomToneMapping( vec3 color ) {
      vec3 film=pow(AgXToneMapping(color),vec3(1.30))*1.10;return clamp(mix(vec3(dot(film,vec3(.2126,.7152,.0722))),film,1.14),0.,1.);}`);
    return THREE.CustomToneMapping;
  }
  // Software rasterisers draw the plain model: detail and the image pass would cost seconds per frame there.
  function isSoftware(renderer){
    const gl=renderer.getContext(),info=gl.getExtension('WEBGL_debug_renderer_info');
    return /swiftshader|llvmpipe|softpipe|basic render|software/i.test(info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):'');
  }
  window.PHAMachineSurfaces={load,createHall,createFloor,contactShadow,dress,withEffect,film,createFinish,isSoftware,classOf,setDetail(on){lit.value=on?1:0;}};
})();
