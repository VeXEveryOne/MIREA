import fs from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {omniModule} from '../../../tools/runtime.mjs';
const {decodeProject}=await omniModule('src/persistence/project.ts');
const {validateUml}=await omniModule('src/notations/uml/validation.ts');
const {buildUmlScene}=await omniModule('src/notations/uml/projection.ts');
const {crossesRect}=await omniModule('src/notations/uml/communication.ts');
const {schemeEngine}=await omniModule('src/notations/scheme/document.ts');
const {flowchartEngine}=await omniModule('src/notations/flowchart/document.ts');
const {erdEngine}=await omniModule('src/notations/erd/document.ts');
const base='4/ППОИС/',source=base+'Исходники/КР_проверка_смысла_диаграмм.json';
const {figures:rows}=JSON.parse(await fs.readFile(source,'utf8'));
const result:any[]=[];
for(const name of new Set(rows.map((r:any)=>r.model)) as Set<string>){
 const blob=await fs.readFile(base+name,'utf8'),doc=await decodeProject(blob);
 const issues=doc.notation==='UML'?validateUml(doc.model):doc.notation==='ERD'?erdEngine.inspect(doc.source).diagnostics:doc.notation==='FLOWCHART'?flowchartEngine.inspect(doc.source).diagnostics:schemeEngine.validate(doc.model);
 const hits:any[]=[];
 if(doc.notation==='UML')for(const sid of new Set(rows.filter((r:any)=>r.model===name).map((r:any)=>r.sheet)) as Set<string>){
  if(sid.startsWith('seq'))continue; // Messages intentionally cross lifelines.
  const scene=buildUmlScene(doc,sid);
  for(const e of scene.edges){
   const points=e.data.geometry?.points;if(!points)continue;
   for(const n of scene.nodes){
    if(n.id.endsWith('::frame')||['partition','lifeline','actor','system'].includes(n.kind)||[e.source,e.target].includes(n.id))continue;
    if(points.some((p:any,i:number)=>i&&crossesRect(points[i-1],p,{...n.position,width:n.width,height:n.height})))hits.push({sheet:sid,edge:e.id,node:n.id});
   }
  }
 }
 result.push({file:name,sha256:createHash('sha256').update(blob).digest('hex'),notation:doc.notation,blocking:issues.filter((i:any)=>i.blocksCommit||i.blocksExport),warning_codes:[...new Set(issues.map((i:any)=>i.code))],unrelated_node_crossings:hits});
}
const failed=result.filter(x=>x.blocking.length||x.unrelated_node_crossings.length);
await fs.writeFile(base+'Исходники/КР_проверка_синтаксиса_моделей.json',JSON.stringify({checked_at:new Date().toISOString(),passed:!failed.length,models:result},null,2)+'\n');
console.log(JSON.stringify({models:result.length,failures:failed}));
if(failed.length)process.exitCode=1;
