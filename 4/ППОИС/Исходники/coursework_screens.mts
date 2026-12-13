// Course-specific editable forms. Practice reports retain their original data.
import fs from 'node:fs/promises';
import path from 'node:path';
export async function buildCourseworkScreens(base:string,dir:string,schemeEngine:any,encodeProject:any){
 const ex=JSON.parse(await fs.readFile(path.join(base,'Исходники/coursework_example.json'),'utf8'));
 const roles=JSON.parse(await fs.readFile(path.join(base,'Исходники/submission_model.json'),'utf8')).roles;
 const m:any={id:'coursework_screens',label:'Курсовая: точная комплектация',elements:[]},nodes:any={};
 let sid='',serial=0;
 const add=(kind:string,id:string,label='',properties:any={})=>m.elements.push({kind,id,label,properties});
 function box(x:number,y:number,w:number,h:number){
  const id='box_'+serial++;add('block',id,'',{shape:'rectangle',role:'generic'});add('view','v_'+id,'',{diagram:sid,element:id});
  nodes['v_'+id]={x:x-w/98,y:y-h/98,width:w/.98,height:h/.98,z:1,style:{fill:'#ffffff',stroke:'#000000',lineWidth:1.1}};
 }
 function text(label:string,x:number,y:number,w:number,h:number,size=30){
  const id='text_'+serial++;add('label',id,label,{text:label});add('view','v_'+id,'',{diagram:sid,element:id});
  nodes['v_'+id]={x,y,width:w,height:h,z:4,style:{fontSize:size,color:'#000000'}};
 }
 function field(label:string,value:string,x:number,y:number,w=660,h=72){
  text(label,x,y,w,40,28);box(x,y+43,w,h);text(value,x+12,y+46,w-24,h-6,30);
 }
 function button(label:string,x:number,y:number,w=570){box(x,y,w,76);text(label,x+10,y+5,w-20,66,30);}
 function table(headers:string[],rows:string[][],x:number,y:number,widths:number[],rh=100,size=30){
  for(const [ri,row] of [headers,...rows].entries()){let xx=x;for(const [ci,v] of row.entries()){
   box(xx,y+ri*rh,widths[ci],rh);text(String(v),xx+8,y+ri*rh+5,widths[ci]-16,rh-10,ri?size:size+1);xx+=widths[ci];
  }}
 }
 function frame(id:string,role:string,title:string,h=1300){
  sid=id;add('diagram',id,title,{type:'general'});box(0,0,1800,h);box(0,0,310,h);box(310,0,1490,110);
  text('ЮКОМС',20,18,270,45,35);text('Карточки товаров',20,70,270,38,27);
  text(title,350,20,900,68,35);text(role,1260,20,510,65,29);
  roles.find((r:any)=>r.name===role).tasks.forEach((s:string,i:number)=>text(s,20,155+i*165,270,140,30));
  text('Выход',20,h-85,270,60,30);
 }
 const parts=ex.parts, money=(v:any)=>Number(v).toLocaleString('ru-RU').replace(/\u00a0/g,' ');
 const policy=ex.policy, components=parts.reduce((s:number,p:any)=>s+Number(p.unit_price_rub)*p.quantity,0), cost=components+Number(policy.assembly_rub)+Number(policy.packaging_rub);
 const raw=(cost*(1+Number(policy.markup_rate))+Number(policy.logistics_rub))/(1-Number(policy.commission_rate));
 const price=Math.ceil(raw/Number(policy.round_step_rub))*Number(policy.round_step_rub);
 const rub=(v:number)=>v.toLocaleString('ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2}).replace(/\u00a0/g,' ')+' руб.';
 frame('catalog','Разработчик','Каталог: точные модели и предложения');
 field('Группа','Все группы',350,140);field('Поставщик','SUP-A (учебный)',1080,140);
 table(['Внутренний SKU','Производитель и точная модель','Остаток','Цена ед., руб.'],parts.map((p:any)=>[p.sku,p.screen_name,'10',money(p.unit_price_rub)]),350,300,[225,760,170,255],108,30);
 text('Ценовые ориентиры: 12.12.2026. Остатки и наблюдения SUP-A — учебный сценарий.',350,1070,1410,60,28);
 button('Выбрать предложение',350,1160,640);
 frame('composition','Разработчик','Состав конфигурации');
 field('Конфигурация / версия',ex.configuration+' / 1',350,140);field('Состояние версии','CHECKED — базовая проверка',1080,140);
 table(['SKU','Точная модель выбранного компонента','Кол-во','Поставщик'],parts.map((p:any)=>[p.sku,p.screen_name,String(p.quantity),'SUP-A']),350,300,[225,760,170,255],108,30);
 text('AM5; DDR5. Учебная оценка питания: 650 Вт ≥ 159,9 Вт.',350,1070,1410,55,28);
 button('Проверить состав',350,1160,600);button('Сохранить новую версию',1000,1160,720);
 frame('revision','Менеджер','Подготовка новой ревизии');
 field('Код продавца',ex.seller_code,350,140);field('Конфигурация / версия',ex.configuration+' / 1',1080,140);
 field('Заголовок',ex.title,350,295,1380,110);
 field('Описание',ex.description,350,490,1380,200);
 field('Наценка / комиссия','20 % / 15 %',350,800);field('Сборка / упаковка / логистика','2 000 / 500 / 700 руб.',1080,800);
 text('Форма ещё не сохранена. Новая ревизия: DRAFT. Шаг 100 руб.; упаковка 0,800 кг.',350,980,1380,100,29);
 button('Рассчитать',350,1160,600);button('Сохранить новую ревизию',1000,1160,720);
 frame('calculation','Менеджер','Результат расчёта');
 field('Карточка / ревизия',ex.seller_code+' / 1',350,140,1380);
 table(['Показатель','Значение'],[['Компоненты',rub(components)],['Себестоимость',rub(cost)],['Цена до округления',rub(raw)],['Цена карточки',rub(price)],['Масса с упаковкой','7,820 кг'],['Базовые проверки','Пройдены; расширенные — по спецификациям']],350,310,[650,730],102,31);
 text('Оценочный расчёт по ценовым ориентирам. Реальная закупка требует подтверждения предложений.',350,1060,1380,90,29);
 button('Открыть карточку',350,1160,600);button('Сохранить новую ревизию',1000,1160,720);
 frame('images','Дизайнер','Изображения черновой ревизии');
 field('Карточка / ревизия',ex.seller_code+' / 1',350,140);field('Состояние','DRAFT — до утверждения',1080,140);
 table(['Файл','Размер','Порядок'],[[ex.image,'1600 × 1600 px','1']],350,310,[740,390,250],110,31);
 box(350,610,440,350);box(480,650,160,265);text('Предварительный просмотр',850,610,850,60,32);
 field('Порядок изображения','1',940,730,660);
 text('После утверждения изменение контента оформляется новой ревизией.',350,1030,1380,85,29);
 button('Выбрать изображение',350,1160,600);button('Сохранить порядок',1000,1160,720);
 frame('approval','Генеральный директор','Согласование ревизии');
 field('Карточка / ревизия',ex.seller_code+' / 1',350,140);field('Состояние','DRAFT — ожидает утверждения',1080,140);
 table(['Проверка','Результат проектного примера'],[['Состав','Версия 1; точные модели зафиксированы'],['Базовая совместимость','AM5 / DDR5; обязательные позиции есть'],['Расширенная совместимость','Требует контроля по паспортам и сборке'],['Цена / себестоимость',money(price)+' / '+money(cost)+' руб.'],['Содержание и изображения','Заполнены; порядок изображения задан']],350,310,[650,730],125,31);
 text('READY разрешено только после закрытия обязательных замечаний.',350,1085,1380,60,29);
 button('Утвердить после проверки',350,1160,640);button('Вернуть на доработку',1040,1160,680);
 frame('publication','Менеджер','Результат внешней попытки');
 field('Карточка / ревизия',ex.seller_code+' / 1',350,140);field('Готовность ревизии','READY — после утверждения',1080,140);
 table(['Ревизия','Попытка','Состояние','Результат'],[['1','1','ACCEPTED','Задача принята']],350,340,[230,230,400,520],125,32);
 text('Учебная внешняя задача: DEMO-TASK-001',350,670,1380,85,33);
 text('Публикация ожидает подтверждения. Новая отправка автоматически не выполняется.',350,820,1380,130,32);
 button('Обновить результат',350,1160,720);
 sid='card';add('diagram',sid,'Заполненная карточка',{type:'general'});
 box(0,0,1500,1940);box(0,0,1500,100);text('ЮКОМС — Карточка товара',25,20,1050,65,37);text('Менеджер',1160,20,310,65,32);
 text(ex.title,40,125,1420,130,37);box(45,285,320,350);box(135,325,145,260);
 text(rub(price),410,300,1030,90,43);text('Масса с упаковкой: 7,820 кг',410,405,1030,70,34);
 text('Артикул '+ex.seller_code+'; версия 1; ревизия 1',410,500,1030,100,32);
 text('READY — состояние после завершения проверок и утверждения',40,675,1420,90,32);
 table(['Позиция','Производитель, точная модель и количество'],parts.map((p:any)=>[p.role,p.screen_name+'; × '+p.quantity+(p.role==='RAM'?' = 32 ГБ':'')]),40,800,[280,1140],112,32);
 text('AMD Radeon Graphics встроена в процессор. Wraith Stealth входит в BOX; отдельные GPU и кулер повторно не учитываются.',40,1620,1420,105,30);
 text('Учебный сценарий; цены — ориентиры на 12.12.2026, наличие не подтверждено. Комплект: системный блок, кабель питания.',40,1740,1420,90,29);
 button('Передать на публикацию',450,1840,600);
 const doc=schemeEngine.create(m);Object.assign(doc.layout.nodes,nodes);
 const issues=schemeEngine.validate(m);if(issues.some((i:any)=>i.blocksCommit||i.blocksExport))throw Error(JSON.stringify(issues));
 const file=path.join(dir,'КР_Экранные_формы.omni');await fs.writeFile(file,await encodeProject(doc)+'\n');
 return ['catalog','composition','revision','calculation','images','approval','publication','card'].map((diagramId,i)=>({file,diagramId,title:'КР_Форма_'+diagramId}));
}
