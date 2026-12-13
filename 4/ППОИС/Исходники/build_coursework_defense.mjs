import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../..');
const runtime='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1209-1414-0_26.1209.1414.0_x64__3k8sg7r9htsxt/dependencies';
const skill='C:/Users/VeX/.codex/plugins/cache/openai-primary-runtime/presentations/26.1209.12334/skills/presentations';
const build=path.join(root,'.cache/ppois-coursework-review/deck');
const {Presentation,PresentationFile}=await import(pathToFileURL(path.join(runtime,'node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')));
const {resolvePresentationFont,makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(skill,'container_tools/native_layout_slots.mjs')));
const font=resolvePresentationFont();
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const ink='#15324F',muted='#526477',accent='#176B87';
const master=deck.masters.add('Основной макет');
addSlideNumber(master,{position:{left:1195,top:665,width:40,height:30},style:{fontFamily:font,fontSize:'11pt',color:muted}});
const layout=deck.layouts.add('Содержание защиты');layout.setParentLayoutId(master.id);
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:64,top:42,width:1150,height:65},style:{fontFamily:font,fontSize:'32pt',bold:true,color:ink}});
const subSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:64,top:115,width:1150,height:60},style:{fontFamily:font,fontSize:'18pt',color:muted}});
function text(s,name,txt,x,y,w,h,size=22,bold=false,color=ink){
 const a=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
 a.text=txt;a.text.style={fontFamily:font,fontSize:`${size}pt`,color,bold,verticalAlignment:'top'};return a;
}
function slide(title,sub,cues,sources){const s=deck.slides.add({layoutId:layout.id});s.background.fill='#FFFFFF';fillLayoutSlot(s,titleSlot,title);fillLayoutSlot(s,subSlot,sub);s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});return s;}
function box(s,name,txt,x,y,w,h){const a=s.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:'#ECF3F7',line:{style:'solid',fill:'#8CA9BA',width:1}});a.text=txt;a.text.style={fontFamily:font,fontSize:'20pt',color:ink,alignment:'center',verticalAlignment:'middle'};return a;}
function note(s,txt){text(s,'Source note',txt,64,657,1080,32,10,false,muted);}

// Academic cover: exact approved wording stays editable.
let s=deck.slides.add();s.background.fill='#FFFFFF';
text(s,'Institution','РТУ МИРЭА\nКурсовая работа по ППОИС',64,52,1150,80,20,false,muted);
text(s,'Title','Проектирование информационной системы формирования и актуализации карточек товаров компьютерных систем на примере ООО «Юкомс»',64,185,1150,270,34,true);
text(s,'Author','Албахтин Иван Витальевич, ИНБО-12-23\nРуководитель: доцент, к.т.н. Борзых Н.Ю.',64,535,1150,90,20);
s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:['Представиться и назвать тему. Главная задача проекта — сохранять согласованность карточки и конкретного состава при изменениях комплектующих.'],sources:['СДО МИРЭА, индивидуальная тема, скорректированная руководителем. https://online-edu.mirea.ru/mod/choicecoursework/view.php?id=948335']});

s=slide('Проблема и цель проекта','Изменение комплектующего затрагивает состав, расчёт и контент карточки',
 ['На примере замены процессора объяснить, почему приходится повторно проверить плату, память, цену и описание. Внутренние процедуры приняты как учебные допущения.'],['Курсовая работа, 1.1–1.2. Практическая работа 1. https://ucoms.ru/']);
text(s,'Panel heading','Исходная технология',64,210,520,45,24,true);
text(s,'Problem','Раздельные модельные ряды и предложения\n\nРучной перенос цены и характеристик\n\nНеясный результат внешней отправки',64,275,525,300,23);
text(s,'Panel heading','Целевой результат',690,210,525,45,24,true);
text(s,'Goal','Версия состава связана с ревизией\n\nРасчёт можно воспроизвести\n\nКаждая попытка публикации имеет свой результат',690,275,525,300,23);
note(s,'Источники: ПР1, ПР7, пояснительная записка');

s=slide('Процесс и ответственность четырёх ролей','Утверждение относится к конкретной подготовленной ревизии',
 ['Пройти один сценарий: менеджер ставит задачу, разработчик сохраняет состав, дизайнер оформляет изображения, директор утверждает. Термин разработчик здесь означает роль специалиста по составу ПК.'],['Курсовая работа, 2.2 и 2.4.3. ПР3, ПР4, ПР10.']);
[['Менеджер','Карточка и публикация'],['Разработчик','Состав и совместимость'],['Дизайнер','Изображения и порядок'],['Генеральный директор','Проверка и утверждение']].forEach((a,i)=>{text(s,'Role '+i,a[0],64,215+i*96,310,55,22,true);text(s,'Task '+i,a[1],420,215+i*96,770,55,22);});
note(s,'Источники: ПР3, ПР4, ПР10');

s=slide('Версии сохраняют основание расчёта','Логическая модель содержит 12 таблиц, 71 поле и 13 внешних ключей',
 ['На схеме показать путь от карточки к предложению. Объяснить составной ключ версии и то, почему использованный состав защищён от изменения.'],['Курсовая работа, 2.3. ПР7: схема schema.sql и протокол Результаты_проверки.json.']);
box(s,'Card','Карточка',64,250,265,80);box(s,'Revision','Ревизия карточки',430,250,350,80);box(s,'Attempt','Попытка публикации',880,250,330,80);
box(s,'Version','Версия состава',430,410,350,80);box(s,'Slot','Позиция состава',430,560,350,70);box(s,'Offer','Предложение',880,560,330,70);
text(s,'Relation 1','1 : N',342,274,80,45,20);text(s,'Relation 2','1 : N',792,274,80,45,20);text(s,'Relation 3','N : 1',550,350,130,45,20);text(s,'Relation 4','1 : N',550,510,130,45,20);text(s,'Relation 5','N : 1',792,574,80,45,20);
note(s,'Упрощённая схема связей. Полные модели приведены в записке и приложении 3');

s=slide('Проверка учебной базы данных','Протокол ПР7 от 07.10.2026 соответствует текущим SQL по SHA-256',
 ['Привести конкретные отказы: отрицательная цена, нарушенная ссылка, нулевое количество, изменение использованной версии. Уточнить границы: испытания выполнены на синтетических данных.'],['ПР7, База_данных/Результаты_проверки.json. Шесть запросов, 22 проверки, 48 записей.']);
text(s,'Records','48',80,240,290,100,54,true,accent);text(s,'Records label','тестовых записей',80,350,290,90,23);
text(s,'Queries','6',500,240,250,100,54,true,accent);text(s,'Queries label','функциональных запросов',500,350,300,100,23);
text(s,'Checks','22',930,240,240,100,54,true,accent);text(s,'Checks label','проверки ограничений и прав',930,350,280,110,23);
text(s,'Scope','Проверка подтверждает целостность выбранных сценариев\nНагрузку и внешнюю публикацию нужно испытать при внедрении',64,520,1150,110,22);
note(s,'Источник: датированный протокол ПР7. Новый запуск БД для курсовой не выполнялся');

s=slide('Контрольный расчёт карточки','Итоговая цена 76 400 руб., масса с упаковкой 7,820 кг',
 ['Раскрыть знаменатель 1 − c: комиссия удерживается от цены продажи. Округление выполняется вверх до шага 100 руб.'],['Курсовая работа, 2.4.2. ПР8, формулы (1)–(6). Протокол ПР7, Q02–Q03.']);
text(s,'Inputs','Компоненты: 51 000 руб.\nСборка: 2 000 руб.\nУпаковка: 500 руб.\nНаценка: 20%, комиссия: 15%\nЛогистика: 700 руб.',64,215,520,350,24);
text(s,'Calculation','Себестоимость = 53 500 руб.\n\nЦена до округления =\n(53 500 × 1,20 + 700) / 0,85\n= 76 352,94 руб.\n\nМасса = 7,020 + 0,800 кг',670,215,540,370,23);
note(s,'Числа относятся к синтетическому примеру и макетам ПР8');

s=slide('Готовность и публикация имеют разные состояния','Внешний исход определяет дальнейшее действие менеджера',
 ['Подчеркнуть, что READY — внутренняя готовность. ACCEPTED сообщает о приёме задачи. UNKNOWN требует сверки, а не безусловного повтора.'],['Курсовая работа, 2.2.2 и 2.4.3. ПР4, ПР7, ПР10.']);
[['DRAFT','Подготовка черновика'],['READY','Внутреннее утверждение'],['ACCEPTED','Площадка приняла задачу'],['PUBLISHED','Публикация подтверждена'],['UNKNOWN','Требуется сверка результата']].forEach((a,i)=>{text(s,'State '+i,a[0],64,210+i*78,340,65,23,true);text(s,'Meaning '+i,a[1],450,210+i*78,750,65,23);});
note(s,'Состояние ревизии и состояние попытки хранятся в разных отношениях');

s=slide('Результат и дальнейшее внедрение','Проект связывает требования, модели, расчёты и пользовательские сценарии',
 ['Закончить результатом: согласованный проект и проверенная структура данных. Для внедрения потребуются обследование с сотрудниками, шлюз, восстановление и испытания. Не заявлять фактическое снижение времени без пилота.'],['Курсовая работа, заключение. ПР1–ПР10.']);
text(s,'Panel heading','Полученный результат',64,215,525,50,24,true);
text(s,'Results','Календарный план: 37 рабочих дней\n\nКлассификатор: 48 классов\n\nВосемь форм и четыре диалога\n\nПроверенная учебная схема БД',64,285,525,310,23);
text(s,'Panel heading','Продолжение проекта',690,215,525,50,24,true);
text(s,'Next steps','Уточнить фактические регламенты\n\nРеализовать интеграционный шлюз\n\nПроверить восстановление и нагрузку\n\nИзмерить эффект на пилоте',690,285,525,310,23);
note(s,'Источник: пояснительная записка и результаты практических работ');

await fs.mkdir(build,{recursive:true});
const candidate=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(deck)).save(candidate);
for(let i=0;i<deck.slides.items.length;i++){const blob=await deck.export({slide:deck.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(build,`slide-${i+1}.png`),new Uint8Array(await blob.arrayBuffer()));}
await fs.mkdir(path.join(build,'out'),{recursive:true});
const validated=path.join(build,'out/validated.pptx');
try{await fs.unlink(validated);}catch{}
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:validated,pythonExecutable:path.join(runtime,'python/python.exe'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000'],fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.join(build,'validation.json')});
await fs.copyFile(validated,path.join(root,'4/ППОИС/Материалы_для_защиты/КР_АлбахтинИВ_презентация.pptx'));
console.log('Created 8 slides');
