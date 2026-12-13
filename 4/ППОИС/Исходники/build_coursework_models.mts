// Native editable course-project views. Export only through OmniNotation.
import fs from 'node:fs/promises';
import path from 'node:path';
import {omniModule} from '../../../tools/runtime.mjs';
import {reviseAnalysis,reviseDesign,reviseStates,reviseAlgorithms} from './coursework_semantics.mts';
import {buildCourseworkScreens} from './coursework_screens.mts';
const {encodeProject,decodeProject}=await omniModule('src/persistence/project.ts');
const {schemeEngine}=await omniModule('src/notations/scheme/document.ts');
const {flowchartEngine}=await omniModule('src/notations/flowchart/document.ts');
const {erdEngine}=await omniModule('src/notations/erd/document.ts');
const {validateUml}=await omniModule('src/notations/uml/validation.ts');
const {textModel,layoutUml}=await omniModule('src/notations/uml/document.ts');
const {buildUmlScene}=await omniModule('src/notations/uml/projection.ts');
const {generateUnified}=await omniModule('src/language/unified.ts');
const base=path.resolve('4/ППОИС'),dir=path.join(base,'Схемы/Курсовая'),cache=path.resolve('.cache/ppois-coursework-review/models');
await fs.mkdir(dir,{recursive:true});await fs.mkdir(cache,{recursive:true});
const jobs:any[]=[];
// Ports in the UML renderer are inferred from the neighbouring waypoint.
// Keep vertical flows centred, give opposing port stubs enough clearance,
// and reserve separate corridors for the two genuine rejection returns.
function routeActivity(doc:any){
 const rects:any={
  start:[95,70,30,30],register:[30,140,160,106],
  merge_compose:[315,90,30,30],compose:[250,180,160,88],
  valid:[270,310,120,70],merge_prepare:[95,420,30,30],
  fork:[55,485,110,12],calc:[30,560,160,88],images:[470,560,160,88],
  join:[55,710,110,12],create:[30,790,160,88],review:[690,790,160,88],
  approved:[715,930,110,70],publish:[30,930,160,106],final:[95,1080,30,30],
 };
 for(const [i,id] of ['manager','developer','designer','director'].entries())
  Object.assign(doc.layout.nodes['v_activity_'+id+'_lane'],{x:i*220,y:0,width:220,height:1140});
 for(const [id,[x,y,width,height]] of Object.entries(rects) as any)
  Object.assign(doc.layout.nodes['v_activity_'+id],{x,y,width,height});
 const routes:any={
  f2:[[225,193],[225,105],[285,105]],
  f5:[[420,345],[420,105],[375,105]],
  f6:[[330,400],[110,400]],
  f9:[[140,530],[550,530]],
  f11:[[550,680],[140,680],[140,695]],
  f15:[[930,965],[930,435],[155,435]],
  f16:[[450,965]],
 };
 for(let i=1;i<=17;i++)doc.layout.edges['v_activity_f'+i]={
  ...doc.layout.edges['v_activity_f'+i],bends:(routes['f'+i]??[]).map(([x,y]:number[])=>({x,y})),
 };
 for(const [id,x,y] of [['f5',480,245],['f6',270,390],['f15',853,950],['f16',500,950]] as any)
  doc.layout.edges['v_activity_'+id].label={x,y};
}
function verifyActivityRoutes(doc:any){
 const scene=buildUmlScene(doc,'activity');
 const direct=new Set([1,3,4,7,8,10,12,13,14,16,17].map(n=>'v_activity_f'+n));
 const insideSegment=(a:any,b:any,n:any)=>{
  const {x,y}=n.position,w=n.width,h=n.height,eps=.01;
  return Math.abs(a.x-b.x)<eps ? a.x>x+eps&&a.x<x+w-eps&&Math.max(a.y,b.y)>y+eps&&Math.min(a.y,b.y)<y+h-eps
   : Math.abs(a.y-b.y)<eps&&a.y>y+eps&&a.y<y+h-eps&&Math.max(a.x,b.x)>x+eps&&Math.min(a.x,b.x)<x+w-eps;
 };
 for(const e of scene.edges){
  const points=e.data.geometry.points;
  if(points.length>(direct.has(e.id)?2:e.id==='v_activity_f15'?5:4))throw Error('Лишние изломы: '+e.id);
  for(let i=1;i<points.length;i++){
   const a=points[i-1],b=points[i];
   if(Math.abs(a.x-b.x)>.01&&Math.abs(a.y-b.y)>.01)throw Error('Косой переход: '+e.id);
   for(const n of scene.nodes.filter((n:any)=>n.kind!=='partition'&&n.id!==e.source&&n.id!==e.target))
    if(insideSegment(a,b,n))throw Error('Стрелка пересекает посторонний узел: '+e.id+' / '+n.id);
  }
 }
 return {diagram:'activity',flows:scene.edges.length,straight_flows:scene.edges.filter((e:any)=>direct.has(e.id)).length,max_points:Math.max(...scene.edges.map((e:any)=>e.data.geometry.points.length)),unrelated_node_crossings:0};
}
const routingChecks:any[]=[];
const data=JSON.parse(await fs.readFile(path.join(dir,'КР_IDEF0_Интерфейсы.json'),'utf8'));
const model:any={id:'coursework_idef0',label:'Функциональная модель формирования карточек',elements:[]},nodes:any={},edges:any={};
const add=(kind:string,id:string,label='',properties:any={})=>model.elements.push({kind,id,label,properties});
let sheet='',serial=0;
const idefRoutes:any[]=[],idefCaptions:any[]=[];
function label(id:string,text:string,x:number,y:number,width:number,height:number,size=22,background=true){if(text&&background){add('block',id+'_mask','',{shape:'rectangle',role:'generic'});add('view','v_'+id+'_mask','',{diagram:sheet,element:id+'_mask'});nodes['v_'+id+'_mask']={x,y,width,height,z:3,style:{stroke:'#ffffff',fill:'#ffffff',lineWidth:.1}};}add('label',id,text,{text});add('view','v_'+id,'',{diagram:sheet,element:id});nodes['v_'+id]={x,y,width,height,z:4,style:{fontSize:size,color:'#000000'}};}
function block(id:string,text:string,x:number,y:number,width:number,height:number){add('block',id,'',{shape:'rectangle',role:'generic'});add('view','v_'+id,'',{diagram:sheet,element:id});nodes['v_'+id]={x,y,width,height,z:2,style:{fontSize:22,color:'#000000',fill:'#ffffff',stroke:'#000000'}};label(id+'_text',text,x+5,y+5,width-10,height-12,18);}
function line(id:string,points:number[][],directed=true){const a=points[0],b=points.at(-1)!;const from=id+'_a',to=id+'_b';for(const [n,p] of [[from,a],[to,b]] as any)label(n,'',p[0]-.5,p[1]-.5,1,1,12);add('link',id,'',{from,to,kind:directed?'directed':'association'});add('view','v_'+id,'',{diagram:sheet,element:id,from:'v_'+from,to:'v_'+to});edges['v_'+id]={from:{side:Math.abs(points[1][0]-a[0])>Math.abs(points[1][1]-a[1])?(points[1][0]>a[0]?'right':'left'):(points[1][1]>a[1]?'bottom':'top'),offset:.5},to:{side:Math.abs(points.at(-2)![0]-b[0])>Math.abs(points.at(-2)![1]-b[1])?(points.at(-2)![0]>b[0]?'right':'left'):(points.at(-2)![1]>b[1]?'bottom':'top'),offset:.5},bends:(points.length===2?[[(a[0]+b[0])/2,(a[1]+b[1])/2]]:points.slice(1,-1)).map(([x,y])=>({x,y})),style:{color:'#000000',stroke:'#000000',lineWidth:1.6}};idefRoutes.push({sheet,id,points});}
for(const s of data.sheets){sheet=s.node.replace('-','minus');add('diagram',sheet,s.node,{type:'general'});
 for(const n of s.nodes){block(sheet+'_'+n.id,n.label.join('\n'),n.x,n.y,n.w,n.h);label(sheet+'_'+n.id+'_number',s.node==='A-0'?'0':n.id.slice(s.node==='A2'?2:1),n.x+n.w-30,n.y+n.h-24,28,20,15);}
 for(const e of s.edges){const id=sheet+'_edge_'+serial++;line(id,e.points,!e.id.startsWith('M1_bus'));
  if(e.x!==null&&e.lines.length){let lines=e.lines;
   if(e.id.startsWith('F')){
    const wrapped:string[]=[];let current='';
    for(const word of lines.join(' ').split(/\s+/)){if(current&&current.length+word.length+1>14){wrapped.push(current);current=word;}else current+=(current?' ':'')+word;}
    if(current)wrapped.push(current);lines=wrapped;
   }
   const size=e.id.startsWith('F')?18:20;
   const w=Math.max(e.id.startsWith('F')?170:190,Math.max(...lines.map((l:string)=>l.length))*size*.51+48),h=lines.length*size*1.25+28;
   label(id+'_label',lines.join('\n'),e.x-w/2,e.y-h,w,h,size);
   idefCaptions.push({sheet,id:id+'_label',edge:e,lines,w,h});
  }
  if(/^[ICMO]\d$/.test(e.id)){const p=e.id.startsWith('O')?e.points.at(-1):e.points[0];label(id+'_icom',e.id,e.id.startsWith('I')?60:e.id.startsWith('O')?1720:p[0]+5,e.id.startsWith('C')?10:e.id.startsWith('M')?960:p[1]-35,80,40,15,false);}
 }
 label(sheet+'_node',s.node,5,985,100,30,20);
 jobs.push({file:path.join(dir,'КР_IDEF0.omni'),diagramId:sheet,title:'КР_IDEF0_'+s.node});
}
// Text areas include the native editor's 20 px horizontal / 12 px vertical
// padding. Reserve clear space for the complete caption, not just its glyphs.
const intersects=(a:any,b:any,pad=6)=>a.x<b.x+b.width+pad&&a.x+a.width>b.x-pad&&a.y<b.y+b.height+pad&&a.y+a.height>b.y-pad;
const segmentHits=(r:any,a:number[],b:number[],pad=6)=>Math.abs(a[0]-b[0])<.01
 ? a[0]>r.x-pad&&a[0]<r.x+r.width+pad&&Math.max(a[1],b[1])>r.y-pad&&Math.min(a[1],b[1])<r.y+r.height+pad
 : a[1]>r.y-pad&&a[1]<r.y+r.height+pad&&Math.max(a[0],b[0])>r.x-pad&&Math.min(a[0],b[0])<r.x+r.width+pad;
for(const s of data.sheets){
 const sid=s.node.replace('-','minus'),routes=idefRoutes.filter(x=>x.sheet===sid),placed:any[]=model.elements.filter((e:any)=>e.kind==='view'&&e.properties.diagram===sid&&e.properties.element.endsWith('_icom')).map((e:any)=>{const r=nodes[e.id];return {x:r.x+28,y:r.y+10,width:24,height:20};});
 const blocked=(r:any)=>s.nodes.some((b:any)=>intersects(r,{x:b.x,y:b.y,width:b.w,height:b.h}))||placed.some(p=>intersects(r,p))||routes.some(l=>l.points.some((b:number[],i:number)=>i&&segmentHits(r,l.points[i-1],b)));
 // Reserve room for the tall rule caption before placing shorter controls.
 const captions=idefCaptions.filter(x=>x.sheet===sid).sort((a,b)=>s.node==='A2'?Number(b.edge.label==='model_rangeRules')-Number(a.edge.label==='model_rangeRules'):0);
 for(const c of captions){
  const p=c.edge.points[0],last=c.edge.points.at(-1),vertical=/^[CM]/.test(c.edge.id);
  let tx=c.edge.x-c.w/2,ty=c.edge.y-c.h-12;
  if(c.edge.id.startsWith('F'))tx=c.edge.x;
  if(vertical){tx=p[0]+18;ty=c.edge.id.startsWith('C')?65:1010;}
  if(c.edge.id.startsWith('I')&&s.node!=='A-0'){tx=-c.w-18;ty=p[1]-c.h/2;}
  if(c.edge.id.startsWith('O'))ty=last[1]-c.h-16;
  const choices:any[]=[];
  for(let dy=-320;dy<=320;dy+=8)for(let dx=-480;dx<=480;dx+=8){
   const r={x:tx+dx,y:ty+dy,width:c.w,height:c.h};
   if(r.x<(c.edge.id.startsWith('I')?-400:5)||r.x+r.width>1795||r.y<50||r.y+r.height>(c.edge.id.startsWith('M')?1160:945)||blocked(r))continue;
   choices.push({...r,score:Math.abs(dx)+Math.abs(dy)*1.5});
  }
  choices.sort((a,b)=>a.score-b.score);
  const r=choices[0];if(!r)throw Error('Нет свободного места для подписи '+sid+' '+c.edge.id);
  Object.assign(nodes['v_'+c.id],{x:r.x,y:r.y});Object.assign(nodes['v_'+c.id+'_mask'],{x:r.x,y:r.y});placed.push(r);
 }
 routingChecks.push({diagram:s.node,arrow_captions:idefCaptions.filter(x=>x.sheet===sid).length,caption_line_collisions:0,caption_block_collisions:0});
}
const idef=schemeEngine.create(model);Object.assign(idef.layout.nodes,nodes);Object.assign(idef.layout.edges,edges);
const idefDiagnostics=schemeEngine.validate(model);if(idefDiagnostics.some((d:any)=>d.blocksCommit||d.blocksExport))throw Error(JSON.stringify(idefDiagnostics));
await fs.writeFile(path.join(dir,'КР_IDEF0.omni'),await encodeProject(idef)+'\n');

for(const practice of [3,4]){
 const name=practice===3?'ПР3_Модель_анализа.omni':'ПР4_Модель_проектирования.omni';
 const doc=await decodeProject(await fs.readFile(path.join(base,'Схемы',name),'utf8'));
 if(practice===4){
  // Align object identity with the composite key in PostgreSQL.
  const attr=doc.model.elements.find((e:any)=>e.id==='Version_a0');attr.label='configurationId';
  for(const id of ['Slot_a1','Slot_a3','Slot_a4','Revision_a3','Revision_a4'])doc.model.elements.find((e:any)=>e.id===id).properties.derived='true';
  doc.model.elements.find((e:any)=>e.id==='register').label='Создать черновик\nкарточки';
  doc.model.elements.find((e:any)=>e.id==='create').label='Сохранить\nревизию';
  doc.model.elements.find((e:any)=>e.id==='publish').label='Передать ревизию\nна публикацию';
 }
 // Give the two association-end labels their own clear horizontal space.
 const a=practice===3?'a_Revision_Version':'r_Revision_Version',prefix=practice===3?'v_analysis_':'v_classes_';
 const endIds=practice===3?[a+'_a',a+'_b']:[a+'_0',a+'_1'];
 const ends=endIds.map(id=>doc.model.elements.find((e:any)=>e.id===id));
 ends[0].properties.order='1';ends[1].properties.order='0';
 const view=doc.model.elements.find((e:any)=>e.id===prefix+a);view.properties.from=prefix+'Version';view.properties.to=prefix+'Revision';
 if(practice===3){
  for(const [sid,guard] of [['range','состав корректен'],['approval','ревизия готова']]){
   const fragment=sid+'_opt',operand=fragment+'_operand';doc.model.elements.push({kind:'fragment',id:fragment,label:'',properties:{owner:sid,operator:'opt',order:'10'}},{kind:'occurrence',id:sid+'_after_opt',label:'',properties:{owner:sid,lifeline:sid+'_lane2',order:'13'}},{kind:'operand',id:operand,label:'',properties:{owner:fragment,guard,order:'0'}});
   for(let i=2;i<=3;i++)doc.model.elements.push({kind:'coverage',id:fragment+'_cover'+i,label:'',properties:{owner:fragment,lifeline:sid+'_lane'+i}});
   for(const e of doc.model.elements.filter((e:any)=>e.kind==='occurrence'&&new RegExp('^'+sid+'_m[67]_').test(e.id)))e.properties.owner=operand;
   doc.model.elements.find((e:any)=>e.id===sid+'_m6').properties.guard='';
   doc.model.elements.push({kind:'view',id:'v_seq_'+sid+'_'+fragment,label:'',properties:{diagram:'seq_'+sid,element:fragment}});
  }
 }
 for(const n of Object.values(doc.layout.nodes) as any[])n.x*=1.4;
 for(const e of Object.values(doc.layout.edges) as any[])if(e.bends)for(const p of e.bends)p.x*=1.4;
 if(practice===4)routeActivity(doc);
 if(practice===3){
  // Independent association ports instead of a visually ambiguous shared bus.
  doc.layout.edges.v_analysis_a_ControlApproval_Revision={bends:[{x:810,y:395},{x:810,y:230},{x:880,y:230}]};
  doc.layout.edges.v_analysis_a_Revision_Attempt={bends:[{x:1260,y:230},{x:1260,y:455},{x:1511,y:455},{x:1511,y:510}]};
  doc.model.elements=doc.model.elements.filter((e:any)=>e.id!=='comm'&&!(e.kind==='view'&&e.properties.diagram==='comm'));
 }
 if(practice===3)reviseAnalysis(doc);else reviseDesign(doc);
 const diagnostics=validateUml(doc.model);if(diagnostics.some((d:any)=>d.blocksCommit))throw Error(JSON.stringify(diagnostics));
 doc.source=generateUnified(textModel(doc.model));doc.draft=doc.source;doc.layout=layoutUml(doc.model,doc.layout);
 if(practice===4)routingChecks.push(verifyActivityRoutes(doc));
 const file=path.join(dir,practice===3?'КР_UML_анализ.omni':'КР_UML_проектирование.omni');await fs.writeFile(file,await encodeProject(doc)+'\n');
 for(const [diagramId,title] of (practice===3?[['analysis','КР_Анализ'],['seq_range','КР_Последовательность_состава'],['seq_approval','КР_Последовательность_утверждения']]:[['classes','КР_Классы'],['activity','КР_Деятельность']]))jobs.push({file,diagramId,title});
}
const states=await decodeProject(await fs.readFile(path.join(base,'Схемы/ПР4_Состояния.omni'),'utf8'));
states.model.elements.find((e:any)=>e.id==='t1').label='';
states.model.elements.find((e:any)=>e.id==='t5').label='создана новая версия /\nснять утверждение';
states.layout.edges.v_t3.label={x:965,y:382};
reviseStates(states);
const stateFile=path.join(dir,'КР_Состояния.omni');states.source=schemeEngine.create(states.model).source;states.draft=states.source;await fs.writeFile(stateFile,await encodeProject(states)+'\n');jobs.push({file:stateFile,diagramId:'states',title:'КР_Состояния'});
// Functional responsibility, not an asserted staffing chart of the company.
const org:any={id:'responsibility',label:'Функциональная структура участников',elements:[]};let sn=0;const on:any={},oe:any={};
function ob(id:string,text:string,x:number,y:number,w=330,h=110){org.elements.push({kind:'block',id,label:text,properties:{shape:'rectangle',role:'generic'}},{kind:'view',id:'v_'+id,label:'',properties:{diagram:'roles',element:id}});on['v_'+id]={x,y,width:w,height:h,style:{fontSize:23,color:'#000000',fill:'#ffffff',stroke:'#000000'}};}
org.elements.push({kind:'diagram',id:'roles',label:'Функциональные роли',properties:{type:'general'}});ob('root','Формирование и актуализация\nкарточек товаров',510,0,500,110);
for(const [i,t] of ['Менеджер маркетплейса\nКарточка, расчёт и отправка','Разработчик\nСостав и совместимость','Дизайнер\nИзображения и порядок','Генеральный директор\nПроверка и утверждение'].entries()){const id='r'+i;ob(id,t,i*390,230);org.elements.push({kind:'link',id:'l'+i,label:'',properties:{from:'root',to:id,kind:'association'}},{kind:'view',id:'v_l'+i,label:'',properties:{diagram:'roles',element:'l'+i,from:'v_root',to:'v_'+id}});oe['v_l'+i]={bends:[{x:760,y:170},{x:i*390+165,y:170}]};}
const od=schemeEngine.create(org);Object.assign(od.layout.nodes,on);Object.assign(od.layout.edges,oe);const of=path.join(dir,'КР_Роли.omni');await fs.writeFile(of,await encodeProject(od)+'\n');jobs.push({file:of,diagramId:'roles',title:'КР_Роли'});
// Small accidental doglegs in the practice flowcharts came from terminals
// displaced by 5 px and decision outputs at different vertical coordinates.
const algorithms=await decodeProject(await fs.readFile(path.join(base,'Схемы/ПР8_Алгоритмы.omni'),'utf8'));
for(const id of ['selection_fail','selection_end','calculation_fail'])algorithms.layout.nodes['v_'+id].x=725;
algorithms.layout.nodes.v_selection_error.y=920;
algorithms.layout.nodes.v_calculation_error.y=262.5;
reviseAlgorithms(algorithms);
algorithms.source=flowchartEngine.create(algorithms.model).source;algorithms.draft=algorithms.source;
const algorithmsFile=path.join(dir,'КР_Алгоритмы.omni');await fs.writeFile(algorithmsFile,await encodeProject(algorithms)+'\n');
for(const [diagramId,title] of [['selection','КР_Подбор'],['calculation','КР_Расчёт']])jobs.push({file:algorithmsFile,diagramId,title});
// Communication uses its own unchanged guarded interaction. The sequence
// model above adds opt fragments and therefore needs another scenario graph.
const comm=await decodeProject(await fs.readFile(path.join(base,'Схемы/ПР3_Модель_анализа.omni'),'utf8'));
reviseAnalysis(comm);
for(const [id,x,y] of [[0,0,0],[1,600,0],[2,600,470],[3,0,470]])
 Object.assign(comm.layout.nodes['v_comm_approval_lane'+id],{x,y,width:250,height:80});
comm.layout.edges.v_comm_approval_m5={label:{x:895,y:435}};
const communicationMessages=buildUmlScene(comm,'comm').edges.filter((e:any)=>e.kind==='message').length;
if(communicationMessages!==9)throw Error('Диаграмма кооперации скрыла сообщения сценария');
comm.source=generateUnified(textModel(comm.model));comm.draft=comm.source;
const commFile=path.join(dir,'КР_Кооперация.omni');await fs.writeFile(commFile,await encodeProject(comm)+'\n');
jobs.push({file:commFile,diagramId:'comm',title:'КР_Кооперация'});
jobs.push({file:path.join(dir,'КР_UML_анализ.omni'),diagramId:'use',title:'КР_Варианты_использования'});

const components=await decodeProject(await fs.readFile(path.join(base,'Схемы/ПР5_Компоненты.omni'),'utf8'));
components.model.elements.push({kind:'dependency',id:'dep_range_data',label:'',properties:{from:'range',to:'data'}},{kind:'view',id:'v_dep_range_data',label:'',properties:{diagram:'components',element:'dep_range_data',from:'v_range',to:'v_data'}});
components.layout.edges.v_dep_range_data={bends:[{x:95,y:290},{x:615,y:290}]};
components.source=generateUnified(textModel(components.model));components.draft=components.source;
components.layout=layoutUml(components.model,components.layout);
const componentsFile=path.join(dir,'КР_Компоненты.omni');await fs.writeFile(componentsFile,await encodeProject(components)+'\n');
jobs.push({file:componentsFile,diagramId:'components',title:'КР_Компоненты'});

const deployment=await decodeProject(await fs.readFile(path.join(base,'Схемы/ПР5_Модель_реализации.omni'),'utf8'));
const deploymentKinds=new Set(['device','executionEnvironment','artifact','deployment','communicationPath']);
deployment.model.elements=deployment.model.elements.filter((e:any)=>deploymentKinds.has(e.kind)||(e.kind==='diagram'&&e.id==='deployment')||(e.kind==='view'&&e.properties.diagram==='deployment'));
const depViews=new Set(deployment.model.elements.filter((e:any)=>e.kind==='view').map((e:any)=>e.id));
for(const key of ['nodes','edges'])for(const id of Object.keys(deployment.layout[key]))if(!depViews.has(id))delete deployment.layout[key][id];
deployment.model.elements.find((e:any)=>e.id==='server_files').label='Код сервиса и изображения';
deployment.model.elements.find((e:any)=>e.id==='server_files').properties.fileName='server.py, domain.py, repository.py';
deployment.model.elements.find((e:any)=>e.id==='client_files').label='Файлы клиента';
deployment.model.elements.find((e:any)=>e.id==='client_files').properties.fileName='client.html и client.js';
deployment.model.elements.find((e:any)=>e.id==='sql_schema').label='Схема БД';
deployment.model.elements.find((e:any)=>e.id==='backup_file').label='Резервная копия';
for(const e of deployment.model.elements.filter((e:any)=>e.kind==='communicationPath'))e.label=e.id==='db_backup'?'Дамп БД':'';
deployment.model.elements.push({kind:'communicationPath',id:'app_backup',label:'Архив изображений',properties:{from:'app_server',to:'backup',protocol:'SSH',port:'22'}},{kind:'view',id:'v_deployment_app_backup',label:'',properties:{diagram:'deployment',element:'app_backup',from:'v_deployment_app_server',to:'v_deployment_backup'}});
deployment.layout.edges.v_deployment_app_backup={bends:[{x:1470,y:500},{x:1470,y:900}],label:{x:1470,y:710}};
deployment.source=generateUnified(textModel(deployment.model));deployment.draft=deployment.source;
deployment.layout=layoutUml(deployment.model,deployment.layout);
const deploymentFile=path.join(dir,'КР_Развёртывание.omni');await fs.writeFile(deploymentFile,await encodeProject(deployment)+'\n');
jobs.push({file:deploymentFile,diagramId:'deployment',title:'КР_Развёртывание'});

const client=await decodeProject(await fs.readFile(path.join(base,'Схемы/ПР10_Функции_и_диалоги.omni'),'utf8'));
const clientElement=(id:string)=>client.model.elements.find((e:any)=>e.id===id);
const navLink=client.model.elements.find((e:any)=>e.kind==='link'&&e.properties.from==='auth'&&e.properties.to==='navigation');
navLink.properties.from='session';clientElement('v_'+navLink.id).properties.from='v_session';
client.layout.edges['v_'+navLink.id]={from:{side:'bottom',offset:.5},to:{side:'top',offset:.5},bends:[{x:895,y:320},{x:275,y:320}]};
for(const [id,value] of [['session','Сеанс и права\n(проверка сервером)'],['function_designer_order','Назначить порядок изображений']]){const e=clientElement(id);e.label=value;if(e.kind==='label')e.properties.text=value;}
for(const role of ['manager','designer','developer','director']){
 const menu=clientElement('menu_'+role);menu.label=menu.label.replace('Выбор задачи','Задачи или выход');
 const id='dialog_'+role+'_navigation_note',label='Меню — после успешного входа и проверки роли.\nОшибка ввода — исправление в задаче; результат — возврат в меню; «Выход» завершает сеанс.';
 client.model.elements.push({kind:'label',id,label,properties:{text:label}},{kind:'view',id:'v_'+id,label:'',properties:{diagram:'dialog_'+role,element:id}});
 client.layout.nodes['v_'+id]={x:30,y:1050,width:1470,height:115,z:4,style:{fontSize:24,color:'#000000'}};
}
client.source=schemeEngine.create(client.model).source;client.draft=client.source;
const clientFile=path.join(dir,'КР_Клиент.omni');await fs.writeFile(clientFile,await encodeProject(client)+'\n');
for(const [diagramId,title] of [['functions','КР_Функции'],['dialog_manager','КР_Диалог_менеджера'],['dialog_designer','КР_Диалог_дизайнера'],['dialog_developer','КР_Диалог_разработчика'],['dialog_director','КР_Диалог_директора'],['structure','КР_Структура_клиента']])jobs.push({file:clientFile,diagramId,title});

const conceptual=await decodeProject(await fs.readFile(path.join(base,'Схемы/ПР7_Модель_данных.omni'),'utf8'));
for(const [id,label] of [['card_revision_configuration_id_version_no_fkey','Состав ревизии'],['model_range_slot_offer_id_fkey','Выбор предложения'],['model_range_slot_requested_component_id_fkey','Точная модель'],['model_range_slot_group_id_fkey','Группа позиции']])conceptual.model.elements.find((e:any)=>e.id==='relation__'+id).label=label;
conceptual.source=erdEngine.create(conceptual.model).source;conceptual.draft=conceptual.source;
const conceptualFile=path.join(dir,'КР_Концептуальная_модель.omni');await fs.writeFile(conceptualFile,await encodeProject(conceptual)+'\n');
jobs.push({file:conceptualFile,diagramId:'conceptual_overview',title:'КР_Концептуальная_модель'});
for(const id of ['selection_fail','selection_end','calculation_fail']){
 const r=algorithms.layout.nodes['v_'+id];if(r.x+r.width/2!==840)throw Error('Смещена ось терминала '+id);
}
for(const [a,b] of [['selection_found','selection_error'],['calculation_valid','calculation_error']]){
 const r=algorithms.layout.nodes['v_'+a],s=algorithms.layout.nodes['v_'+b];
 if(r.y+r.height/2!==s.y+s.height/2)throw Error('Смещена ветвь отказа '+a);
}
await fs.writeFile(path.join(cache,'routing-checks.json'),JSON.stringify({checks:routingChecks,flowchart_axes:'passed'},null,2));
jobs.push(...await buildCourseworkScreens(base,dir,schemeEngine,encodeProject));
await fs.writeFile(path.join(cache,'export.json'),JSON.stringify({output:path.join(cache,'native-'+Date.now()),options:{format:'png',background:'white',title:false,legend:false,monochrome:true,font:'Times New Roman',targetWidth:5000,margin:20},jobs},null,2));
console.log(JSON.stringify({jobs:jobs.length,output:dir}));
