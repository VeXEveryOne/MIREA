// Apply the 30.11.2026 scope and calendar annotations without rebuilding models.
import fs from 'node:fs/promises';
import path from 'node:path';
import {MODEL_DIR, omniModule} from './runtime.mjs';
const {decodeProject, encodeProject}=await omniModule('src/persistence/project.ts');
const {textModel}=await omniModule('src/notations/uml/document.ts');
const {textModel:structuredText}=await omniModule('src/notations/structured/document.ts');
const {generateUnified}=await omniModule('src/language/unified.ts');
const {calculateSchedule}=await omniModule('src/notations/gantt/schedule.ts');
const {validateUml}=await omniModule('src/notations/uml/validation.ts');

for(const file of ['ИМ_ПР8-10_UML.omni','ИМ_ПР9-10_Архитектура.omni','ИМ_ПР11_Гант.omni','ИМ_ПР6_FURPS.omni']){
 const doc=await decodeProject(await fs.readFile(path.join(MODEL_DIR,file),'utf8'));
 const elements=doc.model.elements, byId=(id:string)=>elements.find((e:any)=>e.id===id);
 if(file==='ИМ_ПР8-10_UML.omni'){
  for(const id of ['seq_ui','seq_service','seq_repository','web','services','importer','access','repository','ozon_adapter']){
   const e=byId(id),note='Входит в нашу ИС подготовки карточек ООО «Юкомс».';
   if(!e.properties.description?.includes(note))e.properties.description=(e.properties.description??'')+' '+note;
  }
  byId('seq_ozon').properties.description='Внешняя система; не входит в разрабатываемую ИС.';
  if(!byId('external_ozon')){
   elements.push({id:'external_ozon',kind:'component',label:'Ozon\n(внешняя система)',properties:{description:'Внешняя платформа; не входит в состав нашей ИС.'}},
    {id:'v_components_external_ozon',kind:'view',label:'',properties:{diagram:'components',element:'external_ozon'}},
    {id:'c_adapter_external',kind:'dependency',label:'API: пакеты и статусы',properties:{from:'ozon_adapter',to:'external_ozon'}},
    {id:'v_components_c_adapter_external',kind:'view',label:'',properties:{diagram:'components',element:'c_adapter_external',from:'v_components_ozon_adapter',to:'v_components_external_ozon'}});
   doc.layout.nodes.v_components_external_ozon={x:1480,y:500,width:330,height:160};
   doc.layout.nodes.v_components_c_adapter_external={x:0,y:0,width:210,height:140};
  }
  byId('components').properties.description='Наши шесть компонентов находятся внутри границы ИС; Ozon — снаружи.';
  byId('sequence').properties.description='Внутри нашей ИС: ui, svc, repo. Менеджер и Ozon — внешние участники взаимодействия.';
 }
 if(file==='ИМ_ПР9-10_Архитектура.omni'){
  byId('systemLane').label='Наша ИС подготовки карточек';
  byId('ozonLane').label='Ozon (внешняя система)';
  byId('deployment').properties.description='Контур нашей ИС: браузерный интерфейс, сервер приложения, БД и отдельное хранилище копий. Внешний Ozon находится вне контура.';
  for(const id of ['frontend','appBuild','dbSchema','backups']){
   const e=byId(id),note='Артефакт нашей ИС.';
   if(!e.properties.description.includes(note))e.properties.description+=' '+note;
  }
 }
 if(doc.notation==='GANTT'){
  const schedule=calculateSchedule(doc.model);
  if(!schedule.complete||schedule.violations.length)throw Error(JSON.stringify(schedule.violations));
  doc.model.label='План реализации ИС · 28.09–18.12.2026';
  for(const e of elements.filter((e:any)=>e.kind==='task'&&e.properties.kind!=='summary')){
   const a=schedule.tasks.get(e.id)!;
   e.properties.description=e.properties.description.replace(/ Календарные даты:.*$/,'')+` Календарные даты: ${a.startDate} — ${a.finishDate}.`;
  }
 }
 if(file==='ИМ_ПР6_FURPS.omni'){
  const req=elements.find((e:any)=>e.properties.code==='X-03');
  req.label='Ограничение проекта: 12 недель, 432 чел.-ч; пересмотр бюджета.';
  for(const k of Object.keys(req.properties))if(req.properties[k].includes('600'))req.properties[k]='Исходный ориентир 600 тыс. руб.; уточнённая смета с резервом 678 648,23 руб. Требуется согласовать увеличение либо сократить объём.';
 }
 if(doc.notation==='UML'){
  const errors=validateUml(doc.model).filter((d:any)=>d.blocksCommit);
  if(errors.length)throw Error(JSON.stringify(errors));
 }
 doc.source=generateUnified(doc.notation==='UML'?textModel(doc.model):structuredText(doc.notation,doc.model));
 doc.draft=doc.source;
 await fs.writeFile(path.join(MODEL_DIR,file),`${await encodeProject(doc)}\n`,'utf8');
 console.log(file);
}
