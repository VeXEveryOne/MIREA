// Course-project corrections kept separate from the independent practice reports.
const find=(doc:any,id:string)=>{const e=doc.model.elements.find((e:any)=>e.id===id);if(!e)throw Error('Missing semantic element '+id);return e;};
const setLabel=(doc:any,id:string,label:string)=>{const e=find(doc,id);e.label=label;if(e.kind==='label')e.properties.text=label;};

export function reviseAnalysis(doc:any){
 setLabel(doc,'UC08','UC08 Задать порядок изображений');
 // Calls/uses do not assert permanent one-to-one ownership of a controller
 // and every entity it processes. Keep multiplicities on domain data only.
 for(const [a,b] of [['FormRange','ControlRange'],['ControlRange','Version'],['FormCard','ControlCard'],['ControlCard','Revision'],['FormApproval','ControlApproval'],['ControlApproval','Revision']]){
  const id='a_'+a+'_'+b,e=find(doc,id);e.kind='dependency';e.properties={from:a,to:b};
  doc.model.elements=doc.model.elements.filter((x:any)=>!(x.kind==='end'&&x.properties.owner===id));
 }
 const words:any={
  range:['Сохранить версию состава','save(состав)','getSlots()','Позиции и предложения','check(состав)','save()','Номер версии','Номер версии или замечания','Номер версии или замечания'],
  approval:['Утвердить ревизию','approve(ревизия)','Получить снимок','Снимок ревизии','check(ревизия)','approve()','READY','Результат или замечания','Результат или замечания'],
 };
 for(const sid of ['range','approval']){
  words[sid].forEach((label:string,i:number)=>setLabel(doc,sid+'_m'+(i+1),label));
  const operand=doc.model.elements.find((e:any)=>e.id===sid+'_opt_operand');
  if(operand)operand.properties.guard='проверка пройдена';
 }
 // A conditional call has a conditional reply on a communication diagram.
 if(doc.model.elements.some((e:any)=>e.kind==='diagram'&&e.id==='comm')){
  find(doc,'approval_m6').properties.guard='проверка пройдена';
  find(doc,'approval_m7').properties.guard='проверка пройдена';
  // OmniNotation encodes a UML sequence expression using an integer and
  // a reference to its enclosing call, rather than a dotted string.
  [[1,1,null],[2,1,1],[3,1,2],[4,2,2],[5,3,2],[6,4,2],[7,5,2],[8,2,1],[9,2,null]].forEach(([id,number,parent])=>{
   const p=find(doc,'approval_m'+id).properties;p.sequence=String(number);
   if(parent)p.call='approval_m'+parent;else delete p.call;
  });
 }
}

export function reviseDesign(doc:any){
 const enums:any={VersionState:['DRAFT','CHECKED','FROZEN'],AttemptState:['NEW','ACCEPTED','PUBLISHED','REJECTED','TEMP_ERROR','UNKNOWN']};
 for(const [id,values] of Object.entries(enums) as any){
  doc.model.elements.push({kind:'enumeration',id,label:id,properties:{}});
  values.forEach((v:string,i:number)=>doc.model.elements.push({kind:'literal',id:id+'_'+v,label:v,properties:{owner:id,order:String(i)}}));
 }
 const state=find(doc,'Version_a3');state.label='state';state.properties.classifier='VersionState';
 find(doc,'ControlRange_op1_return').properties.classifier='CheckResult';
 find(doc,'ControlApproval_op1_return').properties.classifier='CheckResult';
 find(doc,'Attempt_a2').label='state';find(doc,'Attempt_a2').properties.classifier='AttemptState';
 find(doc,'Attempt_op0_p0').label='state';find(doc,'Attempt_op0_p0').properties.classifier='AttemptState';
 Object.assign(find(doc,'Attempt_a1').properties,{lower:'0',upper:'1'});
 // An editable DRAFT version can be empty or have unresolved offers. The
 // nonempty/resolved requirement is checked before CHECKED and calculation.
 find(doc,'r_Version_Slot_1').properties.lower='0';
 for(const id of ['Slot_a1','Slot_a3','Slot_a4'])Object.assign(find(doc,id).properties,{lower:'0',upper:'1'});
 setLabel(doc,'compose','Подготовить и\nпроверить состав');
 find(doc,'f15').properties.to='merge_compose';
 find(doc,'v_activity_f15').properties.to='v_activity_merge_compose';
 doc.layout.edges.v_activity_f15={...doc.layout.edges.v_activity_f15,bends:[{x:930,y:965},{x:930,y:70},{x:330,y:70}]};
 // With both rejection paths returning before composition, the remaining
 // one-input merge has no function and is removed.
 find(doc,'f6').properties.to='fork';find(doc,'v_activity_f6').properties.to='v_activity_fork';
 const removed=new Set(['merge_prepare','member_merge_prepare','f7','v_activity_merge_prepare','v_activity_f7']);
 doc.model.elements=doc.model.elements.filter((e:any)=>!removed.has(e.id));
 delete doc.layout.nodes.v_activity_merge_prepare;delete doc.layout.edges.v_activity_f7;
}

export function reviseStates(doc:any){
 setLabel(doc,'draft_action0','entry / показать снимок ревизии');
 setLabel(doc,'draft_action1','do / ожидать проверки');
 setLabel(doc,'draft_action2','exit / передать на проверку');
 setLabel(doc,'t2','запрос утверждения');
 setLabel(doc,'t3','[проверка пройдена]');
 setLabel(doc,'t4','[есть замечания] / показать замечания');
 setLabel(doc,'t5','создана новая версия\nили ревизия / снять готовность');
}

export function reviseAlgorithms(doc:any){
 setLabel(doc,'selection_valid','Позиции допустимы?\nn ≥ 1; qᵢ — целые > 0');
 setLabel(doc,'selection_init','Упорядочить позиции; i = 1;\nвыбранный список пуст; U = 0');
 setLabel(doc,'selection_filter','Совпадает группа / модель;\nостаток − U(o) ≥ qᵢ;\n0 ≤ t − tнабл ≤ 24 ч');
 doc.layout.nodes.v_selection_filter.height=140;
 find(doc,'selection_valid').properties.expression=find(doc,'selection_valid').label;
 setLabel(doc,'selection_next','Добавить выбор; U += qᵢ\nдля предложения; i = i + 1');
 setLabel(doc,'selection_error','Нет доступного\nпредложения');
 Object.assign(doc.layout.nodes.v_selection_error,{y:910,height:135});
 // The return merges into the existing vertical stem above the decision
 // (GOST 19.701-90, 4.2.3). This is a line junction, not a UML initial node
 // or a broken-line connector. Both paths share the final incoming stem.
 doc.layout.edges.v_selection_edge_423={bends:[{x:275,y:1400},{x:12,y:1400},{x:12,y:545},{x:275,y:545}],from:{side:'bottom',offset:.5},to:{side:'top',offset:.5}};
 // Separate the two failure outcomes so their lines need not cross the
 // successful loop exit. Every symbol is entered from above or the left.
 for(const [id,kind,label,rect] of [
  ['selection_input_error','output','Ошибка входных\nданных',{x:650,y:245,width:380,height:135}],
  ['selection_input_fail','end','Конец',{x:725,y:435,width:230,height:60}],
 ] as any){
  doc.model.elements.push({kind,id,label,properties:{owner:'selection_algorithm'}},{kind:'view',id:'v_'+id,label:'',properties:{diagram:'selection',element:id}});
  doc.layout.nodes['v_'+id]={...rect,style:{fontSize:26,color:'#000000'}};
 }
 find(doc,'selection_edge_415').properties.to='selection_input_error';find(doc,'v_selection_edge_415').properties.to='v_selection_input_error';
 doc.layout.edges.v_selection_edge_415={bends:[],from:{side:'right',offset:.5},to:{side:'left',offset:.5},label:{x:565,y:292.5}};
 doc.model.elements.push({kind:'flow',id:'selection_input_failure_end',label:'',properties:{from:'selection_input_error',to:'selection_input_fail'}},
  {kind:'view',id:'v_selection_input_failure_end',label:'',properties:{diagram:'selection',element:'selection_input_failure_end',from:'v_selection_input_error',to:'v_selection_input_fail'}});
 doc.layout.edges.v_selection_input_failure_end={bends:[],from:{side:'bottom',offset:.5},to:{side:'top',offset:.5}};
 doc.layout.edges.v_selection_edge_418={bends:[{x:1090,y:630},{x:1090,y:1180},{x:840,y:1180}],from:{side:'right',offset:.5},to:{side:'top',offset:.5},label:{x:565,y:610}};
 // U is only the amount already selected in THIS calculation, not a
 // reservation at a supplier. No external stock mutation is implied.
}
