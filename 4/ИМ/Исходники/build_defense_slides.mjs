// Editable local PowerPoint decks for practices 13–16.
import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const ROOT=path.resolve(HERE,'../../..');
const runtime=process.env.CODEX_RUNTIME_ROOT;
if(!runtime)throw Error('Set CODEX_RUNTIME_ROOT to the bundled dependencies directory.');
const nodeModules=path.join(runtime,'node/node_modules');
process.env.RUNTIME_NODE_MODULES=nodeModules;
const require=createRequire(path.join(runtime,'node/package.json'));
const {Presentation,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const skill=process.env.PRESENTATIONS_SKILL_DIR;
if(!skill)throw Error('Set PRESENTATIONS_SKILL_DIR to the installed Presentations skill.');
const {finalizePresentation,makeSpeakerNotesParagraphs,applyPresentationChartFont}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(skill,'container_tools/native_layout_slots.mjs')).href);
const content=JSON.parse(await fs.readFile(path.join(HERE,'defense_content.json'),'utf8'));
const output=path.resolve(process.argv[2]??path.join(ROOT,'.cache/im-13-16/slides-v1'));
await fs.mkdir(output,{recursive:true});
const F='Arial',C={ink:'#132C43',body:'#263642',muted:'#60717D',accent:'#006F78',grid:'#D7E0E4',light:'#F3F7F8',white:'#FFFFFF'};
const L={style:'solid',fill:C.grid,width:1};
const fontPolicy={basis:'design',families:[F]};
let deck,bodyLayout,titleSlot,sourceSlot;

function text(s,value,x,y,w,h,size=21,bold=false,color=C.body,align='left',name='Body'){
  const sh=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
  sh.text=value;sh.text.style={typeface:F,fontSize:`${size}pt`,bold,color,alignment:align,verticalAlignment:'top',autoFit:'none',insets:0,wrap:'square'};
  return sh;
}
function box(s,label,x,y,w,h,size=19,fill=C.white){
  const sh=s.shapes.add({name:'Diagram node '+label,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:C.accent,width:1.6}});
  sh.text=label;sh.text.style={typeface:F,fontSize:`${size}pt`,color:C.ink,alignment:'center',verticalAlignment:'middle',insets:10,autoFit:'none'};
  return sh;
}
function connect(s,a,b,from='right',to='left',dashed=false){return s.shapes.connect(a,b,{kind:from===to?'elbow':'straight',fromSide:from,toSide:to,line:{style:dashed?'dashed':'solid',fill:C.accent,width:1.7},tail:{type:'triangle',width:'sm',length:'sm'}});}
function seg(s,x1,y1,x2,y2,arrow=false,dashed=false){
  const flip=x2<x1||y2<y1;
  return s.shapes.add({name:'Diagram connection',geometry:'connector',kind:'straight',position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.abs(x2-x1),height:Math.abs(y2-y1)},line:{style:dashed?'dashed':'solid',fill:C.accent,width:1.5},...(arrow?{[flip?'head':'tail']:{type:dashed?'arrow':'triangle',width:'sm',length:'sm'}}:{})});
}
function nativeTable(s,headers,rows,widths,{x=64,y=185,w=1152,h=410,size=18}={}){
  const values=[headers,...rows];const tb=s.tables.add({rows:values.length,columns:headers.length,left:x,top:y,width:w,height:h,values,columnWidths:widths});
  tb.styleOptions={headerRow:false,bandedRows:false};
  tb.borders.assign({style:'solid',fill:C.grid,width:1});
  for(let r=0;r<values.length;r++)for(let c=0;c<headers.length;c++){
    const cell=tb.getCell(r,c);cell.fill=C.white;
    cell.text.style={typeface:F,fontSize:`${size}pt`,bold:r===0,color:r===0?C.ink:C.body,verticalAlignment:'middle',alignment:c>0&&/^[-+\d\s.,%₽]+$/.test(String(values[r][c]))?'right':'left',insets:10};
  }
  return tb;
}
function setup(){
  deck=Presentation.create({slideSize:{width:1280,height:720}});
  const master=deck.masters.add('Body master');
  bodyLayout=deck.layouts.add('Academic body');bodyLayout.setParentLayoutId(master.id);
  titleSlot=defineLayoutSlot(bodyLayout,{name:'Title',type:'title',index:0,position:{left:64,top:40,width:1152,height:62},style:{typeface:F,fontSize:'32pt',bold:true,color:C.ink,insets:0,autoFit:'none'}});
  sourceSlot=defineLayoutSlot(bodyLayout,{name:'Source',type:'body',index:1,position:{left:64,top:671,width:1060,height:25},style:{typeface:F,fontSize:'10.5pt',color:C.muted,insets:0,autoFit:'none'}});
  addSlideNumber(master,{position:{left:1160,top:671,width:56,height:25},style:{typeface:F,fontSize:'11pt',color:C.muted,alignment:'right',insets:0}});
}
function notes(s,data){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[data.speech],sources:data.sources.map(x=>content.sources[x])});}
function makeSlide(data){
  const s=deck.slides.add({layoutId:bodyLayout.id});s.background.fill=C.white;
  fillLayoutSlot(s,titleSlot,data.title);
  fillLayoutSlot(s,sourceSlot,data.sources.length===1&&data.sources[0]==='report'?'Источник: единый отчёт ИМ, проект ООО «Юкомс»':'Источники: '+[...new Set(data.sources.map(x=>({report:'проект ООО «Юкомс»',ibm:'IBM',atlassian:'Atlassian',incident:'Atlassian',change:'Atlassian',cern:'CERN',portal:'CERN',sber:'СберФакторинг'}[x])))].join(', '));
  if(data.subtitle)text(s,data.subtitle,64,114,1152,58,17.5,false,C.muted,'left','Subtitle');
  notes(s,data);return s;
}
async function cover(spec,data){
  const coverMaster=deck.masters.add('Cover master');
  const layout=deck.layouts.add('Academic cover');layout.setParentLayoutId(coverMaster.id);
  const s=deck.slides.add({layoutId:layout.id});s.background.fill=C.white;
  const logo=await fs.readFile(path.join(HERE,'defense_assets/mirea.png'));
  s.images.add({blob:logo.buffer.slice(logo.byteOffset,logo.byteOffset+logo.byteLength),contentType:'image/png',fit:'contain',alt:'Эмблема РТУ МИРЭА',position:{left:64,top:48,width:86,height:98}});
  text(s,'РТУ МИРЭА\nИнформационный менеджмент',184,64,960,90,20,false,C.ink);
  text(s,data.title,64,208,1152,260,42,true,C.ink,'left','Title');
  text(s,data.subtitle,64,486,1152,55,22,false,C.muted,'left','Subtitle');
  text(s,'Албахтин И.В., ИНБО-12-23\nПреподаватель: Пяткин В.В.',64,568,1100,76,19);
  const date=text(s,'7 декабря 2026 г.',64,664,900,28,13.5,false,C.muted);date.text.italic=true;
  notes(s,data);
}
function columns(s,d){
  text(s,d.leftTitle,64,192,542,50,23,true,C.ink,'left','Panel heading');
  text(s,d.rightTitle,674,192,542,50,23,true,C.ink,'left','Panel heading');
  d.left.forEach((v,i)=>text(s,v,64,264+i*88,542,78,21));
  d.right.forEach((v,i)=>text(s,v,674,264+i*88,542,78,21));
}
function flow(s,d){
  const gap=25,w=(1152-gap*(d.steps.length-1))/d.steps.length;
  const nodes=d.steps.map((v,i)=>box(s,v,64+i*(w+gap),240,w,148,d.steps.length>5?18:19));
  for(let i=1;i<nodes.length;i++)connect(s,nodes[i-1],nodes[i]);
  text(s,d.detail,64,464,1152,130,23,false,C.body);
}
function chart(s,d,kind){
  const c=s.charts.add('bar',{position:{left:64,top:198,width:745,height:390},categories:d.categories,series:[{name:kind==='case_chart'?'Обращения в неделю':'Взвешенный балл',values:d.values,fill:C.accent,valuesFormatCode:kind==='case_chart'?'0':'0.00'}],barOptions:{direction:'column',grouping:'clustered',gapWidth:110},hasLegend:false,xAxis:{textStyle:{typeface:F,fontSize:'17pt'},line:{style:'solid',fill:C.grid,width:1}},yAxis:{min:0,max:kind==='case_chart'?800:2,numberFormatCode:kind==='case_chart'?'0':'0.0',textStyle:{typeface:F,fontSize:'14pt'},majorGridlines:{style:'solid',fill:C.grid,width:1}},dataLabels:{showValue:true,showLegendKey:false,showCategoryName:false,showSeriesName:false,showPercent:false,position:'outEnd',numberFormatCode:kind==='case_chart'?'0':'0.00',textStyle:{typeface:F,fontSize:'18pt',color:C.ink}},chartFill:C.white,plotAreaFill:C.white,chartLine:{style:'solid',fill:'none',width:0}});
  applyPresentationChartFont(c,{fontFamily:F});
  // Explicit sizes are restored after applying the family helper.
  c.xAxis.textStyle={typeface:F,fontSize:'17pt'};c.yAxis.textStyle={typeface:F,fontSize:'14pt'};
  text(s,kind==='case_chart'?'Обращения в неделю':'Балл из 2',64,606,745,34,16,false,C.muted);
  d.detail.forEach((v,i)=>text(s,v,864,220+i*116,352,94,21,i===0));
}
function dependency(s){
  const a=box(s,'Услуга публикации',420,188,430,85,23,C.light);
  const b=box(s,'Приложение',90,368,280,86,21);const c=box(s,'База данных',500,368,280,86,21);const d=box(s,'Адаптер Ozon',910,368,280,86,21);
  connect(s,a,b,'bottom','top');connect(s,a,c,'bottom','top');connect(s,a,d,'bottom','top');
  text(s,'У записи об изменении сохраняются версия поставки, результат испытаний и способ восстановления',90,540,1100,100,23);
}
function organization(s){
  const top=box(s,'Генеральный директор',423,180,434,72,22,C.light);
  const names=['Менеджер','Производство','Склад','Дизайнер','ИТ-поддержка'];
  const ns=names.map((n,i)=>box(s,n,64+i*236,350,208,90,19));
  for(const n of ns)connect(s,top,n,'bottom','top');
  text(s,'В границах: подготовка, проверка и публикация карточек',64,510,1152,54,23,true,C.ink);
  text(s,'Сборка, доставка, бухгалтерский учёт и замена складской системы остаются вне первой версии',64,578,1152,66,21);
}
function components(s){
  const ns=[box(s,'Веб-интерфейс',64,200,300,88),box(s,'Прикладные сервисы',490,200,300,88),box(s,'Импорт источников',916,200,300,88),box(s,'Доступ и аудит',64,444,300,88),box(s,'Репозиторий данных',490,444,300,88),box(s,'Адаптер Ozon',916,444,300,88)];
  connect(s,ns[0],ns[1]);connect(s,ns[2],ns[1],'left','right');
  connect(s,ns[1],ns[3],'bottom','top');connect(s,ns[1],ns[4],'bottom','top');connect(s,ns[1],ns[5],'bottom','top');
  text(s,'Одна поставка приложения, отдельные контракты модулей',64,602,1152,43,21,false,C.muted);
}
function sequence(s){
  const people=['Менеджер','Интерфейс','Сервис','Репозиторий','Ozon'],xs=[140,390,640,890,1140];
  people.forEach((v,i)=>{box(s,v,xs[i]-94,165,188,62,18);seg(s,xs[i],227,xs[i],626,false,true);});
  const msgs=[[0,1,'1. Отправить карточку'],[1,2,'2. Запустить публикацию'],[2,3,'3. Сохранить попытку'],[3,2,'4. Идентификатор попытки'],[2,4,'5. Передать пакет'],[4,2,'6. Идентификатор обработки'],[2,3,'7. Записать идентификатор'],[2,1,'8. Показать номер попытки'],[2,4,'9. Запросить результат'],[4,2,'10. Статус и замечания'],[2,3,'11. Сохранить результат'],[2,1,'12. Обновить статус']];
  msgs.forEach(([a,b,label],i)=>{const y=258+i*31+(i>=8?10:0);seg(s,xs[a],y,xs[b],y,true,[3,5,7,9,11].includes(i));text(s,label,Math.min(xs[a],xs[b])+8,y-22,Math.abs(xs[b]-xs[a])-15,24,13.5,false,C.body,'center');});
}
function deployment(s){
  const a=box(s,'Рабочие места\nБраузер',64,254,286,124,23,C.light);
  const b=box(s,'Серверная ВМ\nПриложение и PostgreSQL',474,232,332,170,22,C.light);
  const c=box(s,'Внешний сервис\nOzon',930,254,286,124,23,C.light);
  const d=box(s,'Отдельное хранилище копий',474,520,332,94,20);
  connect(s,a,b);connect(s,b,c);connect(s,b,d,'bottom','top');
  text(s,'HTTPS',365,285,100,40,16,false,C.muted);text(s,'API',834,285,75,40,16,false,C.muted);
  text(s,'Начальная оценка: 4 vCPU, 8 ГБ RAM, SSD 100 ГБ',64,168,1152,48,21);
}
function gantt(s){
  const rows=[['1','Обследование и требования','Ан., рук.',0,10,true],['1.1','Обследование','Ан.',0,5],['1.2','Требования','Ан., рук.',5,5],['2','Проектирование','Ан., разр.',10,10,true],['2.1','Данные и версии','Вед. разр.',10,5],['2.2','Интерфейсы и правила','Ан., разр.',10,10],['3','Разработка','Разр.',15,25,true],['3.1','Справочники и состав','Разр.',15,15],['3.2','Расчёты и карточки','Разр.',25,10],['3.3','Обмен и аудит','Вед., адм.',30,10],['4','Внедрение','Команда',40,20,true],['4.1','Испытания','Тест.',40,5],['4.2','Обучение и пилот','Ан., эксп.',45,10],['4.3','Приёмка','Рук., адм.',55,5]];
  const gx=660,gw=548,rh=28,sy=218;
  text(s,'ИСР и работа',64,172,430,37,17,true,C.ink);text(s,'Исполнители',475,172,185,37,17,true,C.ink);
  for(let w=0;w<12;w++){text(s,'Н'+(w+1),gx+w*gw/12,177,gw/12,34,13.5,true,C.ink,'center');seg(s,gx+w*gw/12,212,gx+w*gw/12,sy+rows.length*rh,false,false);}
  rows.forEach(([id,label,who,start,dur,summary],i)=>{
    const y=sy+i*rh;text(s,id+'  '+label,summary?64:86,y,390,26,summary?14.5:14,!!summary);text(s,who,475,y,177,26,13.5);
    const bar=s.shapes.add({name:'Gantt '+id,geometry:'rect',position:{left:gx+start*gw/60,top:y+4,width:dur*gw/60,height:summary?9:17},fill:summary?C.ink:C.accent,line:{style:'solid',fill:'none',width:0}});
  });
  text(s,'Ан. — аналитик, рук. — руководитель, адм. — администратор, эксп. — эксперты',64,625,1152,31,11.5,false,C.muted);
}
function budget(s){
  nativeTable(s,['Статья','Тыс. ₽'],[['Труд исполнителей','512'],['Среда проекта','20'],['Резерв','60'],['Лимит','592']],[500,190],{x:64,y:206,w:690,h:360,size:22});
  text(s,'532 тыс. ₽',838,220,370,75,38,true,C.ink);text(s,'базовая стоимость',838,307,370,64,22);
  text(s,'600 тыс. ₽',838,412,370,75,38,true,C.ink);text(s,'ограничение проекта',838,500,370,64,22);
  text(s,'Резерв составляет 11,28% базы и расходуется по подтверждённым отклонениям',64,607,1152,48,19.5,false,C.muted);
}
function economics(s){
  nativeTable(s,['Сценарий','Валовой эффект, ₽/мес.','Чистый эффект, ₽/мес.','Окупаемость, мес.'],[['Осторожный','14 000','4 000','148,00'],['Базовый','35 000','25 000','23,68'],['Благоприятный','61 250','51 250','11,55']],[300,290,290,272],{y:212,h:284,size:18});
  text(s,'Базовый расчёт: 592 000 / (35 000 − 10 000) = 23,68 месяца',64,548,1152,48,23,true,C.ink);
  text(s,'Стоимость освобождённого времени требует подтверждения полезным результатом',64,610,1152,42,19.5,false,C.muted);
}
async function build(kind){
  const spec=content[kind];setup();
  for(const data of spec.slides){
    if(data.type==='cover'){await cover(spec,data);continue;}
    const s=makeSlide(data);
    switch(data.type){
      case 'columns':columns(s,data);break;
      case 'flow':flow(s,data);break;
      case 'table':nativeTable(s,data.headers,data.rows,data.headers[1]==='Число'?[390,130,632]:data.headers.length===3?[282,405,465]:undefined,{y:data.subtitle?203:178,h:data.rows.length>5?438:410,size:data.rows.length>5?17.5:19});break;
      case 'case_chart':case 'comparison_chart':chart(s,data,data.type);break;
      case 'dependency':dependency(s);break;
      case 'organization':organization(s);break;
      case 'components':components(s);break;
      case 'sequence':sequence(s);break;
      case 'deployment':deployment(s);break;
      case 'gantt':gantt(s);break;
      case 'budget':budget(s);break;
      case 'economics':economics(s);break;
      case 'references':data.items.forEach((v,i)=>text(s,v,64,192+i*79,1152,64,22));break;
      default:throw Error('Unknown slide type '+data.type);
    }
  }
  const dir=path.join(output,kind);await fs.mkdir(dir,{recursive:true});
  const candidate=path.join(dir,'candidate.pptx');await (await PresentationFile.exportPptx(deck)).save(candidate);
  execFileSync(path.join(runtime,'python/python.exe'),[path.join(HERE,'prepare_chart_workbooks.py'),candidate,kind==='thematic'?content.sources.sber:content.sources.report+', таблица 7.2. Аналитические баллы от 0 до 2.'],{encoding:'utf8'});
  const chartSlide=kind==='thematic'?6:8;
  const finalDir=path.join(output,'output');await fs.mkdir(finalDir,{recursive:true});
  const finalPath=path.join(finalDir,spec.stem+'.pptx');
  const tableOwners=spec.slides.map((s,i)=>['table','budget','economics'].includes(s.type)?i+1:null).filter(Boolean);
  const receipt=await finalizePresentation({workspaceDir:output,candidatePath:candidate,finalPath,pythonExecutable:path.join(runtime,'python/python.exe'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],fontPolicy,requestedContentSlideCount:spec.slides.length-1,requiredNativeTableOwnerSlides:tableOwners,requiredNativeChartOwnerSlides:[chartSlide],verifyArtifactToolImport:true,receiptPath:path.join(dir,'validation.json')});
  console.log(kind+': '+finalPath);
  // Final PPTX is rendered with PowerPoint by export_defense.ps1.
  await fs.writeFile(path.join(dir,'slide-count.json'),JSON.stringify({count:spec.slides.length,receipt},null,2));
}
for(const kind of ['thematic','project'])await build(kind);
