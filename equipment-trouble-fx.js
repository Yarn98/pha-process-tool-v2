/* Visible defects on the running 3D equipment (window.PHAEquipmentTroubleFx). create(id, stage) returns
   {apply(severity 0..1.2, seconds, model), dispose()}; dispose restores every material, node and scale it touched.
   Product surfaces are bent and coloured in the shader (machine-surfaces.js withEffect) so the rig's own motion goes
   on underneath; deposits, slack film and loose pellets are small extra meshes. Sizes are exaggerated for reading. */
(function(){
  'use strict';
  const COMMON=`uniform float uS,uT;
    float phaHash(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}
    float phaNoise(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
      return mix(mix(mix(phaHash(i),phaHash(i+vec3(1,0,0)),f.x),mix(phaHash(i+vec3(0,1,0)),phaHash(i+vec3(1,1,0)),f.x),f.y),
        mix(mix(phaHash(i+vec3(0,0,1)),phaHash(i+vec3(1,0,1)),f.x),mix(phaHash(i+vec3(0,1,1)),phaHash(i+vec3(1,1,1)),f.x),f.y),f.z);}
    // One spot per grid cell of size c that is filled with the given chance: returns its height 0..1.
    float phaSpots(vec2 p,vec2 c,float chance,float r){vec2 q=p/c,i=floor(q);float h=phaHash(vec3(i,7.));if(h>chance)return 0.;
      vec2 o=.3+.4*vec2(phaHash(vec3(i,1.)),phaHash(vec3(i,2.)));vec2 d=(q-i-o)*c;return exp(-dot(d,d)/(r*r*(.5+h/max(chance,.01))));}`;
  const f=value=>Number(value).toFixed(5);
  const BROWN=0x5a3a14;

  function toolkit({THREE,root,meta}){
    const undo=[],frame=[],uniforms={uS:{value:0},uT:{value:0}},surfaces=window.PHAMachineSurfaces;
    // World units travel in playback seconds: the line speed of the rig times its time scale.
    const speed=(meta.teaching?.line_speed_m_min||3)/60*(meta.teaching?.time_scale||1);
    const nameOf=mesh=>mesh.name+'|'+(mesh.parent?.name||'');
    const pick=pattern=>{const list=[];root.traverse(node=>{if(node.isMesh&&nameOf(node).split('|').some(name=>pattern.test(name)))list.push(node);});return list;};
    // Vertex-exact: the box of a roll caught at 45 degrees would otherwise come out 1.4 times too large.
    const box=pattern=>{const bounds=new THREE.Box3();root.updateMatrixWorld(true);pick(pattern).forEach(mesh=>bounds.expandByObject(mesh,true));return bounds;};
    // Defect shading on the picked meshes; meshes sharing a material share the copy.
    function paint(meshes,effect){
      const copies=new Map();
      for(const mesh of meshes){
        const source=mesh.material;
        if(!copies.has(source))copies.set(source,surfaces.withEffect(source,{...effect,uniforms,
          vertex:COMMON+(effect.path?'\nattribute float phaS;varying float vPhaS;':'')+'\n'+(effect.vertex||'void phaFx(inout vec3 p,vec3 n){}').replace(/\{/,effect.path?'{vPhaS=phaS;':'{'),
          fragmentHead:COMMON+(effect.path?'\nvarying float vPhaS;':'')+(effect.fragmentHead||'')}));
        mesh.material=copies.get(source);undo.push(()=>{mesh.material=source;});
      }
      undo.push(()=>copies.forEach(copy=>copy.dispose()));
      return [...copies.values()];
    }
    /* Distance along the product path per vertex (attribute phaS), from the thread spans that the rigs carry for
       their start-up sequence. */
    function path(filter=()=>true){
      const nodes=[];root.updateMatrixWorld(true);
      root.traverse(node=>{const span=node.userData.thread_s;if(span&&!node.userData.thread_extra&&filter(node))nodes.push({node,s0:span[0],s1:span[1]});});
      nodes.sort((a,b)=>a.s0-b.s0);
      const centre=item=>item.centre||=new THREE.Box3().setFromObject(item.node).getCenter(new THREE.Vector3());
      const meshes=[];
      nodes.forEach((item,i)=>{
        const before=centre(nodes[Math.max(0,i-1)]),after=centre(nodes[Math.min(nodes.length-1,i+1)]),way=after.clone().sub(before);way.z=0;way.normalize();
        item.node.traverse(mesh=>{
          if(!mesh.isMesh)return;meshes.push(mesh);
          if(mesh.geometry.attributes.phaS)return;
          const position=mesh.geometry.attributes.position,data=new Float32Array(position.count),point=new THREE.Vector3(),half=(item.s1-item.s0)*.55;
          for(let k=0;k<position.count;k++){point.fromBufferAttribute(position,k).applyMatrix4(mesh.matrixWorld).sub(item.centre);data[k]=(item.s0+item.s1)/2+Math.max(-half,Math.min(half,point.dot(way)));}
          mesh.geometry.setAttribute('phaS',new THREE.BufferAttribute(data,1));
        });
      });
      return {nodes,meshes};
    }
    // Middle line of the product in the side view between two path distances: sample(0..1) -> [x, y].
    function middle(nodes,from,to){
      const bins=new Map(),point=new THREE.Vector3();
      for(const {node} of nodes)node.traverse(mesh=>{
        if(!mesh.isMesh)return;const {position,phaS}=mesh.geometry.attributes;
        for(let k=0;k<position.count;k++){const s=phaS.getX(k);if(s<from-.02||s>to+.02)continue;
          point.fromBufferAttribute(position,k).applyMatrix4(mesh.matrixWorld);const key=Math.round(s/.006),bin=bins.get(key)||[0,0,0,0];
          bin[0]+=s;bin[1]+=point.x;bin[2]+=point.y;bin[3]++;bins.set(key,bin);}
      });
      const line=[...bins.values()].map(([s,x,y,n])=>[s/n,x/n,y/n]).sort((a,b)=>a[0]-b[0]);
      return u=>{const s=from+(to-from)*u;let i=line.findIndex(row=>row[0]>=s);if(i<0)i=line.length-1;if(i===0)return line[0].slice(1);
        const [a,b]=[line[i-1],line[i]],k=Math.min(1,Math.max(0,(s-a[0])/Math.max(1e-6,b[0]-a[0])));return [a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k];};
    }
    function add(mesh,parent=root){parent.add(mesh);undo.push(()=>{mesh.removeFromParent();mesh.geometry.dispose();mesh.material.dispose();mesh.dispose?.();});return mesh;}
    function matter(color,roughness=.38){
      const source=[...pick(/./)].map(mesh=>mesh.material).find(material=>/^Polymer/.test(material.name)&&!material.transparent),copy=source?surfaces.withEffect(source,{key:'plain',uniforms,vertex:COMMON+'\nvoid phaFx(inout vec3 p,vec3 n){}'}):new THREE.MeshStandardMaterial();
      copy.color.set(color);copy.roughness=roughness;copy.name='Polymer / deposit';return copy;
    }
    // Uneven lumps: `place(i)` gives [x, y, z, size, stretch]; lump i appears once the severity passes its turn.
    function lumps(count,material,place,parent=root){
      const shape=new THREE.SphereGeometry(1,18,12),position=shape.attributes.position,point=new THREE.Vector3();
      for(let i=0;i<position.count;i++){point.fromBufferAttribute(position,i);point.multiplyScalar(1+.16*Math.sin(point.x*4.1+1)*Math.sin(point.y*3.7)+.12*Math.sin(point.z*5.3+2));position.setXYZ(i,point.x,point.y,point.z);}
      shape.computeVertexNormals();
      const mesh=add(new THREE.InstancedMesh(shape,material,count),parent),dummy=new THREE.Object3D(),seeds=Array.from({length:count},(_,i)=>place(i));
      mesh.frustumCulled=false;mesh.castShadow=true;mesh.name='PHATroubleLumps';
      frame.push((severity,time)=>{
        seeds.forEach((seed,i)=>{
          const [x,y,z,size,stretch=1]=typeof seed==='function'?seed(time,severity):seed,grown=Math.min(1,Math.max(0,severity*1.25-i/count*.55));
          dummy.position.set(x,y,z);dummy.rotation.set(i*1.3,i*2.1,i*.7);dummy.scale.set(size*grown,size*grown*stretch,size*grown);if(stretch!==1)dummy.rotation.set(0,i*2.1,0);
          dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);
        });
        mesh.instanceMatrix.needsUpdate=true;mesh.visible=severity>.01;
      });
      return mesh;
    }
    /* A loose stretch of web between two path distances. shape(u, severity, time, [x, y]) moves the original line;
       the rig's own segments inside the stretch are hidden while the example runs. */
    function slack(route,from,to,width,shape){
      const inside=route.nodes.filter(({s0,s1})=>s0>=from-1e-4&&s1<=to+1e-4);if(!inside.length)return;
      const [a,b]=[inside[0].s0,inside[inside.length-1].s1],line=middle(route.nodes,a,b),N=72;
      const source=inside[0].node.isMesh?inside[0].node.material:inside[0].node.children.find(child=>child.isMesh).material;
      const material=surfaces.withEffect(source,{key:'plain',uniforms,vertex:COMMON+'\nvoid phaFx(inout vec3 p,vec3 n){}'});material.side=THREE.DoubleSide;
      const geometry=new THREE.PlaneGeometry(1,1,N,6),mesh=add(new THREE.Mesh(geometry,material)),position=geometry.attributes.position;
      mesh.name='PHATroubleSlack';mesh.frustumCulled=false;mesh.castShadow=true;
      frame.push((severity,time)=>{
        for(const {node} of inside)node.visible=false;
        for(let i=0;i<=N;i++){
          const [x,y]=shape(i/N,severity,time,line(i/N));
          for(let k=0;k<=6;k++)position.setXYZ(k*(N+1)+i,x,y,(k/6-.5)*width);
        }
        position.needsUpdate=true;geometry.computeVertexNormals();
      });
      undo.push(()=>inside.forEach(({node})=>{node.visible=true;}));
    }
    // Finer triangles where a defect bends a long straight part between its end rings.
    function dense(meshes,limit){
      for(const mesh of meshes){const source=mesh.geometry,fine=refine(THREE,source,limit);mesh.geometry=fine;undo.push(()=>{mesh.geometry=source;fine.dispose();});}
      return meshes;
    }
    const hide=pattern=>{const nodes=[];root.traverse(node=>{if(pattern.test(node.name))nodes.push(node);});frame.push(()=>nodes.forEach(node=>{node.visible=false;}));undo.push(()=>nodes.forEach(node=>{node.visible=true;}));};
    return {THREE,root,speed,uniforms,undo,frame,pick,box,paint,path,middle,add,matter,lumps,slack,dense,hide};
  }
  const random=seed=>{const x=Math.sin(seed*127.1+311.7)*43758.5453;return x-Math.floor(x);};
  const smooth=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t);};
  const bezier=(p,u)=>[0,1].map(i=>(1-u)**3*p[0][i]+3*(1-u)**2*u*p[1][i]+3*(1-u)*u*u*p[2][i]+u**3*p[3][i]);
  // Triangles split until no edge is longer than `limit`, so a flat plate can bend smoothly.
  function refine(THREE,geometry,limit){
    const flat=geometry.index?geometry.toNonIndexed():geometry.clone(),read=(name,i)=>new THREE.Vector3().fromBufferAttribute(flat.attributes[name],i),position=[],normal=[];
    const split=(a,b,c,depth)=>{
      const edges=[[a,b],[b,c],[c,a]].map(([p,q])=>p.p.distanceTo(q.p)),longest=Math.max(...edges);
      if(longest<limit||depth>9){for(const v of [a,b,c]){position.push(...v.p);normal.push(...v.n);}return;}
      const i=edges.indexOf(longest),[p,q,r]=[[a,b,c],[b,c,a],[c,a,b]][i],m={p:p.p.clone().add(q.p).multiplyScalar(.5),n:p.n.clone().add(q.n).normalize()};
      split(p,m,r,depth+1);split(m,q,r,depth+1);
    };
    for(let i=0;i<flat.attributes.position.count;i+=3)split(...[0,1,2].map(k=>({p:read('position',i+k),n:read('normal',i+k)})),0);
    flat.dispose();
    const result=new THREE.BufferGeometry();result.setAttribute('position',new THREE.Float32BufferAttribute(position,3));result.setAttribute('normal',new THREE.Float32BufferAttribute(normal,3));return result;
  }

  /* ---- Shared looks ---- */
  // Lumps or blisters riding along strands: radial bumps, one chance per cell of the path.
  const beads=(tool,{key,cell,chance,radius,height,color,rough})=>{
    const route=tool.path();
    tool.paint(route.meshes,{key,path:true,vertex:`varying float vBead;float bead(vec3 p){float s=phaS-uT*${f(tool.speed)};float side=floor(p.z*400.+.5*sign(p.z));float lane=floor(p.z/.0125);
        return phaSpots(vec2(s+lane*.37,atan(p.y-1.,p.z-(lane+.5)*.0125)*.002),vec2(${f(cell)},.0065),${f(chance)}*min(1.,uS*1.1),${f(radius)});}
      void phaFx(inout vec3 p,vec3 n){float b=bead(p);vBead=b;p+=n*b*${f(height)}*min(1.,uS*1.3);}`,
      fragmentHead:'varying float vBead;',fragment:`diffuseColor.rgb=mix(diffuseColor.rgb,vec3(${color}),smoothstep(.15,.75,vBead)*min(1.,uS*1.2));`,
      normal:rough?`normal=normalize(normal+normalMatrix*(vec3(phaNoise(vPhaPos*900.),phaNoise(vPhaPos*900.+9.),phaNoise(vPhaPos*900.+17.))-.5)*uS*${f(rough)});`:''});
  };
  // Lens-like points in a film: a dark core with a bright ring; `across` is the coordinate over the width.
  const fisheyes=(across,speed)=>`{float w=${across},s=vPhaS-uT*${f(speed)};float a=phaSpots(vec2(s,w),vec2(.046,.034),.62*min(1.,uS*1.1),.0042),b=phaSpots(vec2(s+.31,w+.17),vec2(.030,.024),.45*min(1.,uS*1.1),.0021);
      float core=smoothstep(.45,.8,max(a,b)),ring=smoothstep(.06,.3,max(a,b))*(1.-core);
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.86,.90,.80),ring*.85);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.10,.09,.03),core);diffuseColor.a=max(diffuseColor.a,max(core,ring)*.95);}`;
  const LANE='float zc=(floor(p.z/.04)+.5)*.04;';
  // The part hangs on the ejector in object space: broad face in y (0 gate end .. -.15) and z, thickness in x.
  const PART=/^(Molded_lid|Molded lid)/;

  const effects={
    'torque-spike'(tool){
      const x0=tool.box(/^FeedPellet/).min.x+.07,natural=()=>tool.matter(0xc9bfa0,.45);
      // Pellets crowd the conveying flights behind the kneading block; some pass through it unmelted.
      tool.lumps(300,natural(),i=>{const z=(random(i+3)-.5)*.058,creep=random(i+11)*.004;
        return time=>[x0+random(i)*.235+creep*Math.sin(time*1.3+i),1.013+random(i+7)*.011-Math.abs(Math.abs(z)-.014)*.35,z,.0034];});
      tool.lumps(90,natural(),i=>{const y=(random(i+40)-.5)*.024,z=(i%2?1:-1)*(.006+random(i+70)*.020);
        return time=>{const u=(random(i+9)+time*.045)%1;return [x0+.24+u*.40,1+y+.008,z,.0032*(1-smooth(.55,1,u))];};});
    },
    'unmelted-gels'(tool){beads(tool,{key:'gels',cell:.030,chance:.55,radius:.0016,height:.0016,color:'.80,.77,.62'});},
    'strand-bubbles'(tool){beads(tool,{key:'bubbles',cell:.017,chance:.85,radius:.0026,height:.0012,color:'.42,.60,.44',rough:.7});},
    'vent-flooding'(tool){
      // The chimney is .07 m square and .10 m high on the flange; its lid stands open at the back.
      const vent=tool.box(/^AtmosphericVent/),x=(vent.min.x+vent.max.x)/2,top=vent.min.y+.10,w=.033,dough=.95;
      // Melt domes out of the opening, then hangs over the front edge and runs down the wall.
      tool.lumps(48,tool.matter(0x3f7a4c,.30),i=>{const r=w*Math.sqrt((i+.5)/48),a=i*2.4,x1=x+Math.cos(a)*r*dough,z1=Math.sin(a)*r*dough;
        return (time,severity)=>[x1,top-.010+(.012+.016*(1-r/w))*Math.min(1.15,severity)+.0012*Math.sin(time*2+i),z1,.011+.003*random(i+5)];});
      tool.lumps(26,tool.matter(0x3f7a4c,.30),i=>{const lane=[-.021,.004,.024][i%3],row=Math.floor(i/3),reach=[.052,.082,.036][i%3];
        return (time,severity)=>[x+lane+.003*Math.sin(row*1.9),top+.004-Math.min(1,severity)*reach*row/8,.036+.004*Math.sin(row*.9),.0105-.0005*row+(row===8?.004:0),1.25];});
    },
    'die-drool'(tool){
      const die=tool.box(/^AdapterAndDie/),tube=tool.box(/^Profile000/),x=Math.max(die.max.x,tube.min.x)+.0015,r=(tube.max.y-tube.min.y)/2;
      tool.lumps(46,tool.matter(BROWN,.34),i=>{const a=i*2.39996,low=(1-Math.sin(a))/2,size=.0016+.0036*random(i+4)*(.4+low);return [x+random(i)*.004,1+Math.sin(a)*(r+size*.5),Math.cos(a)*(r+size*.5),size,1+low*.7*random(i+8)];});
      tool.paint(tool.path().meshes,{key:'drool',path:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',
        fragment:`{float a=atan(vPhaWorld.y-1.,vPhaWorld.z),s=vPhaS-uT*${f(tool.speed)};float line=phaSpots(vec2(a*.016,0.),vec2(.0105,1.),.75,.0011);
          float bit=phaSpots(vec2(s,a*.016),vec2(.16,.02),.55,.0035);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.12,.075,.02),min(1.,uS)*max(line*.65*smoothstep(.25,.6,phaNoise(vec3(s*14.,a*3.,1.))),bit));}`});
    },
    surging(tool){
      tool.paint(tool.dense(tool.pick(/^(Profile|CutPiece|FirstPiece)/),.02),{key:'surging',vertex:`void phaFx(inout vec3 p,vec3 n){float x=p.x-uT*${f(tool.speed)};
          float w=sin(x*15.7)*.62+sin(x*27.3+1.7)*.38;vec2 c=vec2(1.,0.);if(abs(p.y-1.)<.05)p.yz=c+(p.yz-c)*(1.+uS*.36*smoothstep(.36,.50,p.x)*w);}`});
    },
    'roll-sticking'(tool){
      const roll=tool.box(/^BottomRoll_body/),centre=roll.getCenter(new tool.THREE.Vector3()),r=(roll.max.y-roll.min.y)/2;
      const route=tool.path(),free=route.nodes.filter(({centre:c})=>c.x>centre.x&&c.x<centre.x+.42&&c.y<centre.y-r*.8);
      if(!free.length)return;tool.hide(/^SheetMarker/);
      tool.slack(route,free[0].s0,free[free.length-1].s1,.48,(u,severity,time,[x,y])=>{
        // Stick and let go: the peel point creeps up the roll and springs back.
        const cycle=(time*.55)%1,hold=.62+.38*(cycle<.82?smooth(0,.82,cycle):1-smooth(.82,1,cycle)),turn=1.15*Math.min(1.15,severity)*hold;
        const end=[centre.x+.40,centre.y-r],peel=[centre.x-Math.sin(turn)*(r+.0015),centre.y-Math.cos(turn)*(r+.0015)],split=turn*r/(turn*r+.42);
        const from=centre.x+.40-(centre.x+.40-x);
        if(severity<.02)return [x,y];
        if(u<split){const a=turn*u/split;return [centre.x-Math.sin(a)*(r+.0015),centre.y-Math.cos(a)*(r+.0015)];}
        const v=(u-split)/(1-split),out=[peel[0]-Math.sin(turn)*.05*severity,peel[1]-.055*severity],back=[centre.x+.16,centre.y-r-.075*severity*hold];
        const p=bezier([peel,out,back,end],v),k=smooth(.85,1,u);return [p[0]*(1-k)+Math.max(from,p[0])*k,p[1]*(1-k)+y*k];
      });
      tool.paint(route.meshes.filter(mesh=>!free.some(({node})=>node===mesh||node===mesh.parent)),{key:'chatter',path:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',
        fragment:`{float s=vPhaS-uT*${f(tool.speed)};float line=smoothstep(.93,1.,sin(s*69.)*.5+.5+.12*(phaNoise(vec3(s*60.,vPhaWorld.z*40.,2.))-.5));
          float on=step(${f(free[free.length-1].s1)},vPhaS)*min(1.,uS);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.80,.84,.76),line*on*.75);diffuseColor.a=mix(diffuseColor.a,.95,line*on);}`});
    },
    'gauge-bands'(tool){
      const band='float z=vPhaWorld.z,g=.95*exp(-pow((z-.115)/.030,2.))-.8*exp(-pow((z-.030)/.034,2.))+.6*exp(-pow((z+.070)/.026,2.))-.7*exp(-pow((z+.150)/.030,2.));';
      tool.paint(tool.path().meshes,{key:'gauge',path:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',
        fragment:`{${band}g*=min(1.1,uS);diffuseColor.rgb*=exp(-g*1.05);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.78,.86,.74),max(0.,-g)*.55);diffuseColor.a=clamp(diffuseColor.a*(1.+g*.55),.10,1.);}`,
        normal:`{float z=vPhaWorld.z,e=.95*exp(-pow((z-.115)/.030,2.))*(z-.115)/.030-.8*exp(-pow((z-.030)/.034,2.))*(z-.030)/.034+.6*exp(-pow((z+.070)/.026,2.))*(z+.070)/.026-.7*exp(-pow((z+.150)/.030,2.))*(z+.150)/.030;
          normal=normalize(normal+mat3(viewMatrix)*vec3(0.,0.,e)*uS*.34);}`});
    },
    'short-shot'(tool){
      tool.paint(tool.pick(PART),{key:'short',local:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',
        fragment:'{float front=.150-.066*min(1.15,uS)+.010*cos(vPhaPos.z*30.)+.003*sin(vPhaPos.z*130.);if(uS>.03&&-vPhaPos.y>front)discard;diffuseColor.rgb*=1.-.28*smoothstep(front-.012,front,-vPhaPos.y)*min(1.,uS);}'});
    },
    'silver-streak'(tool){
      tool.paint(tool.pick(PART),{key:'silver',local:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',fragmentHead:'float vStreak;',
        fragment:`{vec2 d=vec2(vPhaPos.z,-vPhaPos.y+.022);float a=atan(d.x,d.y),r=length(d);float n1=phaNoise(vec3(a*34.,r*16.,3.)),n2=phaNoise(vec3(a*90.,r*26.,8.));
          vStreak=smoothstep(.58,.74,n1*.68+n2*.38)*smoothstep(.01,.05,r)*min(1.1,uS);if(abs(vPhaNormal.x)<.7)vStreak=0.;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.80,.85,.80),vStreak*.88);}`,
        normal:'normal=normalize(normal+normalMatrix*vec3(0.,phaNoise(vPhaPos*700.)-.5,phaNoise(vPhaPos*700.+5.)-.5)*vStreak*.8);'});
    },
    flash(tool){
      const {THREE}=tool,part=tool.pick(PART)[0];if(!part)return;
      part.geometry.computeBoundingBox();const {min,max}=part.geometry.boundingBox,steps=420,geometry=new THREE.BufferGeometry(),position=new Float32Array((steps+1)*6),index=[];
      const width=max.z-min.z,height=max.y-min.y,round=2*(width+height);
      // Walk round the parting line; the fin reaches out by an uneven amount.
      const edge=s=>{s=((s%round)+round)%round;if(s<width)return [max.y,min.z+s,1,0];s-=width;if(s<height)return [max.y-s,max.z,0,1];s-=height;if(s<width)return [min.y,max.z-s,-1,0];return [min.y+s-width,min.z,0,-1];};
      const reach=i=>{const s=i/steps*Math.PI*2;return Math.max(0,.0070+.0052*Math.sin(s*3+1)+.0040*Math.sin(s*5+.4)+.0018*Math.sin(s*13+2)+.0006*Math.sin(s*31));};
      for(let i=0;i<steps;i++)index.push(i*2,i*2+1,i*2+2,i*2+2,i*2+1,i*2+3);
      geometry.setIndex(index);geometry.setAttribute('position',new THREE.BufferAttribute(position,3));
      const material=tool.matter(0x4f8f60,.3);material.side=THREE.DoubleSide;material.transparent=true;material.opacity=.82;
      const fin=tool.add(new THREE.Mesh(geometry,material),part);fin.name='PHATroubleFin';fin.frustumCulled=false;
      tool.frame.push(severity=>{
        for(let i=0;i<=steps;i++){const [y,z,ny,nz]=edge(i/steps*round),r=reach(i%steps)*Math.min(1.2,severity)*1.5,x=max.x-.004;
          position.set([x,y,z,x,y+ny*r,z+nz*r],i*6);}
        geometry.attributes.position.needsUpdate=true;geometry.computeVertexNormals();fin.visible=severity>.02;
      });
    },
    'sink-mark'(tool){
      const dip=[[-.040,-.034],[-.040,.034],[-.105,0]].map(([y,z])=>`{vec2 d=(vPhaPos.yz-vec2(${f(y)},${f(z)}))/.0135;float g=exp(-dot(d,d));vDip+=g;vTilt+=d*g;}`).join('');
      tool.paint(tool.pick(PART),{key:'sink',local:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',fragmentHead:'float vDip=0.;vec2 vTilt=vec2(0.);',
        fragment:`vDip=0.;vTilt=vec2(0.);if(abs(vPhaNormal.x)>.7){${dip}}diffuseColor.rgb*=1.-.42*vDip*min(1.,uS);`,normal:'normal=normalize(normal+normalMatrix*vec3(0.,-vTilt)*1.5*min(1.1,uS));'});
    },
    warpage(tool){
      const meshes=tool.pick(PART),mold=tool.root.getObjectByName('MovingMold');
      tool.dense(meshes,.010);
      const free={value:1};tool.uniforms.uFree=free;
      tool.paint(meshes,{key:'warp',local:true,vertex:'uniform float uFree;void phaFx(inout vec3 p,vec3 n){float y=(p.y+.075)/.075,z=p.z/.075;p.x+=uFree*min(1.15,uS)*(.026*y*y+.012*z*z+.006*y*z-.010);}'});
      // Inside the closed mould the part is still flat; it bows once it is free.
      const closed=mold?.position.x;tool.frame.push(()=>{if(mold)free.value=smooth(.05,.16,Math.abs(mold.position.x-(tool.closedMold??closed)));});
    },
    'bubble-instability'(tool){
      const film=tool.box(/^FilmBubble/),y0=film.min.y,y1=y0+(film.max.y-y0)*.56,centre=film.getCenter(new tool.THREE.Vector3());
      tool.hide(/^(FilmMarker|BubbleMarker|HotAirMarker)/);
      tool.paint(tool.pick(/^FilmBubble/),{key:'wobble',vertex:`varying float vNeck;void phaFx(inout vec3 p,vec3 n){float u=clamp((p.y-${f(y0)})/${f(y1-y0)},0.,1.),e=sin(3.14159*u);e*=e*.35+.65*e;
          vec2 c=vec2(${f(centre.x)},${f(centre.z)});float pulse=1.+uS*e*(.26*sin(u*15.-uT*2.4)+.08*sin(u*27.-uT*4.1));vNeck=pulse;p.xz=c+(p.xz-c)*pulse;
          p.x+=uS*.095*e*sin(uT*1.7+u*5.2);p.z+=uS*.070*e*cos(uT*1.3+u*4.1);}`,
        // Bulges are thin and pale, necks thick and dark; the film is drawn less clear so that its outline reads.
        fragmentHead:'varying float vNeck;',fragment:'diffuseColor.rgb*=mix(1.,1.65-.75/clamp(vNeck,.6,1.4),min(1.,uS));diffuseColor.a=mix(diffuseColor.a,.86,min(1.,uS)*.8);'});
    },
    'film-fisheyes'(tool){
      const film=tool.box(/^FilmBubble/),centre=film.getCenter(new tool.THREE.Vector3());
      const route=tool.path();
      tool.paint(route.meshes,{key:'fisheye',path:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',
        fragment:fisheyes(`vPhaWorld.y<${f(film.max.y-.7)}?atan(vPhaWorld.z-${f(centre.z)},vPhaWorld.x-${f(centre.x)})*.08:vPhaWorld.z`,tool.speed)});
    },
    'parison-sag'(tool){
      tool.paint(tool.pick(/^HollowParison/),{key:'sag',vertex:`void phaFx(inout vec3 p,vec3 n){float u=clamp((1.34-p.y)/.24,0.,1.);
          float r=1.-uS*.46*exp(-pow((u-.30)/.24,2.))+uS*.62*smoothstep(.52,.96,u);p.xz=vec2(.35,0.)+(p.xz-vec2(.35,0.))*r;p.y-=uS*.055*u*u;}`,
        fragment:'diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.40,.62,.42),min(1.,uS)*.7*exp(-pow((clamp((1.34-vPhaWorld.y)/.24,0.,1.)-.30)/.22,2.)));'});
    },
    'uneven-wall'(tool){
      tool.paint(tool.pick(/^(FormedBottle|ReleasedBottleMesh)/),{key:'wall',local:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',
        fragment:`{float y=vPhaPos.y,side=.5+.5*sin(atan(vPhaPos.z,vPhaPos.x)+.6);float thin=exp(-pow((y-.128)/.020,2.))*(.55+.45*side)+.55*exp(-pow((y-.030)/.012,2.))*side,thick=1.-smoothstep(.0,.026,y);
          float k=min(1.1,uS);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.74,.86,.74),thin*k*.8);diffuseColor.a*=1.-.78*thin*k;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.03,.16,.06),thick*k*.8);diffuseColor.a=mix(diffuseColor.a,1.,thick*k);}`});
    },
    'draw-resonance'(tool){web(tool,'resonance','.085-.115*sin((phaS-uT*'+f(tool.speed)+')*13.5)','float w=sin((vPhaS-uT*'+f(tool.speed)+')*13.5);diffuseColor.rgb*=1.-.55*uS*max(0.,-w)+0.;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.80,.88,.78),uS*.5*max(0.,w));diffuseColor.a=clamp(diffuseColor.a*(1.-uS*.62*w),.08,1.);');},
    'neck-in'(tool){web(tool,'neckin','.27','float reach=.24*(1.-.27*uS),bead=smoothstep(.72,.93,abs(vPhaWorld.z)/reach)*min(1.,uS);diffuseColor.rgb*=1.-.62*bead;diffuseColor.a=mix(diffuseColor.a,.97,bead);');},
    'unstable-release'(tool){
      const chill=tool.box(/^ChillRoll_body/),second=tool.box(/^SecondRoll_body/),c=chill.getCenter(new tool.THREE.Vector3()),R=(chill.max.y-chill.min.y)/2,d=second.getCenter(new tool.THREE.Vector3()),r=(second.max.y-second.min.y)/2;
      const route=tool.path(),wrapped=route.nodes.filter(({centre:p})=>Math.hypot(p.x-d.x,p.y-d.y)<r*1.25&&p.x<d.x+.01&&p.y>d.y+r*.05);
      if(!wrapped.length)return;tool.hide(/^FilmMarker/);
      const from=wrapped[0].s0,to=wrapped[wrapped.length-1].s1,end=wrapped[wrapped.length-1].centre;
      tool.slack(route,from,to,.48,(u,severity,time,[x,y])=>{
        const wander=.62+.38*Math.sin(time*1.9)*Math.cos(time*.7+1),turn=.62*Math.min(1.15,severity)*wander;if(severity<.02)return [x,y];
        const reach=turn*R,split=reach/(reach+.16),out=a=>[c.x-Math.sin(a)*(R+.001),c.y-Math.cos(a)*(R+.001)];
        if(u<split)return out(turn*u/split);
        const v=(u-split)/(1-split),peel=out(turn),k=smooth(.55,1,v),a=[peel[0]-.050*severity,peel[1]-.012],b=[end.x-.045*severity,end.y+.05];
        const p=bezier([peel,a,b,[end.x,end.y]],v);return [p[0]*(1-k)+x*k,p[1]*(1-k)+y*k];
      });
      // The jerky release swings the web tension: the free span up to the third roll flutters.
      tool.paint(route.meshes.filter(mesh=>!wrapped.some(({node})=>node===mesh||node===mesh.parent)),{key:'peelmarks',path:true,vertex:`void phaFx(inout vec3 p,vec3 n){float q=clamp((p.x-${f(d.x+.03)})/.46,0.,1.);if(p.y<${f(d.y-r+.03)})p.y-=min(1.15,uS)*.030*sin(q*3.14159)*(.62+.38*sin(uT*3.3))+uS*.007*sin(q*3.14159)*sin(q*15.-uT*5.+p.z*7.);}`,
        fragment:`{float s=vPhaS-uT*${f(tool.speed)},on=step(${f(to)},vPhaS)*min(1.,uS);float line=smoothstep(.90,1.,sin(s*48.+2.*phaNoise(vec3(s*6.,vPhaWorld.z*9.,1.)))*.5+.5);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.82,.88,.80),line*on*.7);diffuseColor.a=mix(diffuseColor.a,.9,line*on);}`});
    },
    ovality(tool){
      const shape='float k=min(1.15,uS);p.y=C+(p.y-C)*(1.-.52*k);p.z=zc+(p.z-zc)*(1.+.42*k);';
      const flow=tool.pick(/^(StrawLanes|StrawLanesDrawn|StrawLead)/);
      tool.paint(flow,{key:'oval',vertex:`void phaFx(inout vec3 p,vec3 n){${LANE}float C=1.;float k=min(1.15,uS)*smoothstep(.75,2.2,p.x);p.y=C+(p.y-C)*(1.-.52*k);p.z=zc+(p.z-zc)*(1.+.42*k);}`});
      tool.paint(tool.pick(/^FirstStraws/),{key:'oval-first',local:true,vertex:`void phaFx(inout vec3 p,vec3 n){${LANE}float C=0.;${shape}}`});
      tool.paint(tool.pick(/^CutStraw/),{key:'oval-cut',local:true,vertex:`void phaFx(inout vec3 p,vec3 n){float zc=0.,C=0.;${shape}}`});
    },
    'cut-cracks'(tool){
      const crack=z=>`{float e=.099-abs(vPhaPos.x);float a=atan(vPhaPos.y,vPhaPos.z-${z});float k=min(1.1,uS);float white=smoothstep(.016,.001,e+.006*phaNoise(vec3(a*3.,vPhaPos.x*90.,1.)));
          float slit=smoothstep(.62,.70,phaNoise(vec3(a*2.6,sign(vPhaPos.x)*3.+floor(vPhaPos.z*30.),5.)));if(uS>.05&&slit>.5&&e<.013*k*phaNoise(vec3(a*1.4,2.,sign(vPhaPos.x)*7.)))discard;
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.90,.92,.88),white*k*.92);diffuseColor.a=mix(diffuseColor.a,1.,white*k);}`;
      tool.paint(tool.pick(/^FirstStraws/),{key:'crack-first',local:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',fragment:crack('((floor(vPhaPos.z/.04)+.5)*.04)')});
      tool.paint(tool.pick(/^CutStraw/),{key:'crack-cut',local:true,vertex:'void phaFx(inout vec3 p,vec3 n){}',fragment:crack('0.')});
    },
    'size-drift'(tool){
      const wave=`sin((p.x-uT*${f(tool.speed)})*48.+lane*.7)*.7+sin((p.x-uT*${f(tool.speed)})*83.+1.)*.3`;
      tool.paint(tool.dense(tool.pick(/^(StrawLanes|StrawLanesDrawn|StrawLead)/),.006),{key:'drift',vertex:`void phaFx(inout vec3 p,vec3 n){${LANE}float lane=zc/.04,k=1.+min(1.15,uS)*.52*smoothstep(.45,.9,p.x)*(${wave});p.y=1.+(p.y-1.)*k;p.z=zc+(p.z-zc)*k;}`});
    }
  };
  // Cast film whose width follows `loss` (share of the width) once it has crossed the air gap.
  function web(tool,key,loss,fragment){
    const route=tool.path(),lip=new tool.THREE.Box3().setFromObject(route.nodes[0].node).max.y,gap=route.nodes[0].s0;
    tool.hide(/^FilmMarker/);
    tool.paint(route.meshes,{key,path:true,vertex:`void phaFx(inout vec3 p,vec3 n){float u=smoothstep(${f(gap)},${f(gap+.085)},phaS);p.z*=1.-min(1.15,uS)*u*(${loss});}`,fragment:'{'+fragment+'}'});
    return lip;
  }

  function create(id,stage){
    const build=effects[id];if(!build||!window.PHAMachineSurfaces)return null;
    const tool=toolkit(stage);tool.closedMold=stage.closedMold;
    try{build(tool);}catch(error){tool.undo.reverse().forEach(step=>step());console.warn('Trouble effect unavailable',id,error?.message);return null;}
    return {
      apply(severity,time){tool.uniforms.uS.value=severity;tool.uniforms.uT.value=time;for(const step of tool.frame)step(severity,time);},
      dispose(){for(const step of tool.undo.reverse())step();tool.undo.length=tool.frame.length=0;}
    };
  }
  window.PHAEquipmentTroubleFx={create,ids:Object.keys(effects)};
})();
