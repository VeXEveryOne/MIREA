"""Independent PR6 cells, appended to the supplied Spark NLP demonstration."""

# %% [markdown]
## Самостоятельная работа — авторство литературных текстов
# Вход: Literature.zip. Выбрана повествовательная проза Чехова, Гоголя и Тургенева.
# Файл literature_review.csv фиксирует границы и исключения для всех 103 кандидатов.
# Пьесы, анкета, рассуждение, сборники и тексты со вставными блоками примечаний
# исключены до разбиения. Два рассказа «Беда» разных лет — разные произведения.
# Томá «Мёртвых душ» остаются одной группой. Решения сделаны до оценки моделей.

# %%
import prepare_literature
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, precision_recall_fscore_support
prepare_literature.main([])
lit_works = [json.loads(line) for line in (WORK / 'literature_works.jsonl').read_text(encoding='utf-8').splitlines()]
AUTHOR_NAMES = ['Чехов', 'Гоголь', 'Тургенев']
AUTHOR_LABELS = {name: index for index, name in enumerate(AUTHOR_NAMES)}
review = pd.read_csv(ROOT / 'literature_review.csv')
display(review.groupby(['author', 'include']).size().unstack(fill_value=0))
lit_meta = pd.DataFrame([{k:v for k,v in w.items() if k != 'text'} for w in lit_works])
display(lit_meta.groupby('author').agg(works=('work_group','nunique'), words=('words','sum')))
assert lit_meta.work_group.nunique() == len(lit_meta)

# %% [markdown]
### Разбиение целых произведений перед нарезкой
# Внутри автора группы сортируются по SHA256(work_group): первые floor(0.6N)
# идут в train, следующие до floor(0.8N) — в valid, остальные — в test.
# Фрагмент содержит ровно 300 слов, шаг 300. Неполный хвост отбрасывается.
# Для train от каждого произведения выбирается не более 50 фрагментов;
# выбор детерминирован по SHA256(work_group:start). Valid и test не сокращаются.

# %%
unit_rows, fragment_rows = [], []
for author in AUTHOR_NAMES:
    works = sorted([w for w in lit_works if w['author'] == author],
                   key=lambda w: (hashlib.sha256(w['work_group'].encode()).hexdigest(), w['work_group']))
    n = len(works)
    assert n >= 6
    for rank, work in enumerate(works):
        split = 'train' if rank < math.floor(.6*n) else 'valid' if rank < math.floor(.8*n) else 'test'
        words = prepare_literature.WORD.findall(work['text'])
        starts = list(range(0, len(words)-299, 300))
        total_fragments = len(starts)
        if split == 'train':
            starts = sorted(sorted(starts, key=lambda x: hashlib.sha256(f'{work["work_group"]}:{x}'.encode()).hexdigest())[:50])
        unit_rows.append(dict(author=author, work_group=work['work_group'], path=work['path'], split=split,
                              words=len(words), full_fragments=total_fragments, used_fragments=len(starts)))
        for start in starts:
            fragment_rows.append(dict(row_id=len(fragment_rows), author=author, work_group=work['work_group'],
                                      split=split, start=start, label=float(AUTHOR_LABELS[author]),
                                      text=' '.join(words[start:start+300])))
lit_units = pd.DataFrame(unit_rows)
lit_fragments = pd.DataFrame(fragment_rows)
lit_units.to_csv(OUT / 'literature_split_works.csv', index=False)
lit_fragments.drop(columns='text').to_csv(OUT / 'literature_split_fragments.csv', index=False)
assert lit_fragments.groupby('work_group').split.nunique().max() == 1
assert lit_fragments.groupby(['author','split']).size().shape[0] == 9
assert lit_fragments.query("split == 'train'").groupby('work_group').size().max() <= 50
# The model sees only the fragment, never a filename, author label or full text.
lit_data = spark.createDataFrame(lit_fragments[['row_id','work_group','split','label','text']]).cache()
lit_train = lit_data.filter("split = 'train'").drop('split')
lit_valid = lit_data.filter("split = 'valid'").drop('split')
lit_test = lit_data.filter("split = 'test'").drop('split')
display(pd.crosstab(lit_units.author, lit_units.split))
display(pd.crosstab(lit_fragments.author, lit_fragments.split))
pd.crosstab(lit_units.author, lit_units.split).plot.bar(figsize=(7,4), rot=0)
plt.xlabel('Автор'); plt.ylabel('Число независимых произведений')
plt.title('Literature — произведения в train, valid и test')
show_plot('literature_corpus')
display(Markdown('Разбиение сохраняет произведение целиком; число произведений и число фрагментов различаются. '
                 'Ограничение train уменьшает доминирование длинных романов, но не уравнивает авторов.'))

# %% [markdown]
### Словесные профили только на train
# Частота слова — доля фрагментов соответствующего автора, содержащих слово.
# Служебные слова сохранены для исследования авторской манеры.

# %%
lit_tokens = text_prep.transform(lit_train)
profile_terms = ['и','не','но','он','она','было','сказал','человек','это','вдруг']
lit_n = {int(r.label):r['count'] for r in lit_train.groupBy('label').count().collect()}
lit_profile = (lit_tokens.select('row_id','label', F.explode(F.array_distinct('tokens')).alias('term'))
    .filter(F.col('term').isin(profile_terms)).groupBy('term','label').count().toPandas())
lit_profile['share'] = [r.count/lit_n[int(r.label)] for r in lit_profile.itertuples()]
lit_profile.to_csv(OUT / 'literature_word_profile.csv', index=False)
profile = lit_profile.pivot(index='term',columns='label',values='share').reindex(profile_terms).fillna(0)
fig, ax = plt.subplots(figsize=(7,5))
im=ax.imshow(profile.to_numpy(),vmin=0,vmax=1,aspect='auto')
ax.set_xticks(range(3),AUTHOR_NAMES); ax.set_yticks(range(len(profile_terms)),profile_terms)
ax.set_xlabel('Автор');ax.set_ylabel('Токен');fig.colorbar(im,ax=ax,label='Доля train-фрагментов')
ax.set_title('Literature — словесный профиль на train')
show_plot('literature_words')
display(Markdown('Служебные и повествовательные слова дают разные профили авторов. '
                 'Профиль зависит и от тематики произведений, поэтому не равен чистой характеристике стиля.'))

# %% [markdown]
### Сравнение BoW, TF–IDF и удаления стоп-слов
# Обучаются NB_BOW, LR_BOW и LR_TFIDF. Для каждого варианта проверяются
# сохранение и удаление стандартных русских стоп-слов. Словарь и IDF
# обучаются исключительно на train. Победитель выбирается по macro-F1 valid
# на уровне произведений; при равенстве — по фрагментам и имени.

# %%
def lit_scores(pred):
    frame = pred.select('row_id','work_group','label','prediction',vector_to_array('probability').alias('p')).toPandas()
    frame[['p0','p1','p2']] = np.array(frame.pop('p').tolist())
    by_work = frame.groupby('work_group',as_index=False).agg(label=('label','first'),
               p0=('p0','mean'),p1=('p1','mean'),p2=('p2','mean'))
    by_work['prediction'] = by_work[['p0','p1','p2']].to_numpy().argmax(axis=1)
    scores = dict(fragment_accuracy=accuracy_score(frame.label,frame.prediction),
                  fragment_macro_f1=f1_score(frame.label,frame.prediction,average='macro',labels=range(3),zero_division=0),
                  work_accuracy=accuracy_score(by_work.label,by_work.prediction),
                  work_macro_f1=f1_score(by_work.label,by_work.prediction,average='macro',labels=range(3),zero_division=0))
    return scores, frame, by_work

lit_models, lit_validation_rows, lit_valid_class_rows = {}, [], []
for base in ['NB_BOW','LR_BOW','LR_TFIDF']:
    for remove in [False, True]:
        name = base + ('_STOP' if remove else '_KEEP')
        begin = perf_counter()
        fitted = make_pipeline(base, stop_words=RU_STOP if remove else None).fit(lit_train)
        seconds = perf_counter()-begin
        metrics, frame, work_frame = lit_scores(fitted.transform(lit_valid))
        voc = next(s for s in fitted.stages if isinstance(s,CountVectorizerModel))
        lit_validation_rows.append(dict(model=name,fit_s=seconds,vocabulary=len(voc.vocabulary),**metrics))
        lit_models[name] = fitted
        for level, scored in [('fragment',frame),('work',work_frame)]:
            precision,recall,f1,support=precision_recall_fscore_support(scored.label,scored.prediction,labels=range(3),zero_division=0)
            for label in range(3):
                lit_valid_class_rows.append(dict(model=name,level=level,author=AUTHOR_NAMES[label],precision=precision[label],recall=recall[label],f1=f1[label],support=int(support[label])))
        frame.to_csv(OUT / f'literature_valid_{name}.csv', index=False)
        work_frame.to_csv(OUT / f'literature_valid_works_{name}.csv', index=False)
lit_validation = pd.DataFrame(lit_validation_rows).sort_values(
    ['work_macro_f1','fragment_macro_f1','model'],ascending=[False,False,True])
lit_validation.to_csv(OUT / 'literature_validation.csv',index=False)
pd.DataFrame(lit_valid_class_rows).to_csv(OUT/'literature_valid_by_author.csv',index=False)
lit_majority = int(lit_fragments.query("split == 'train'").label.value_counts().sort_index().idxmax())
valid_fragments=lit_fragments.query("split == 'valid'")
valid_works=lit_units.query("split == 'valid'")
baseline_valid=dict(fragment_macro_f1=f1_score(valid_fragments.label,np.full(len(valid_fragments),lit_majority),labels=range(3),average='macro',zero_division=0),
                    work_macro_f1=f1_score(valid_works.author.map(AUTHOR_LABELS),np.full(len(valid_works),lit_majority),labels=range(3),average='macro',zero_division=0))
(OUT/'literature_baseline_valid.json').write_text(json.dumps(baseline_valid,indent=2),encoding='utf-8')
display(lit_validation.round(4))
for level in ['fragment','work']:
    display(Markdown('F1 каждого автора на valid, уровень: '+level))
    class_metrics=pd.DataFrame(lit_valid_class_rows)
    display(class_metrics.query('level == @level').pivot(index='model',columns='author',values='f1').round(4))
lit_best_name = lit_validation.iloc[0]['model']
lit_best = lit_models[lit_best_name]
print('Выбран исключительно по valid:',lit_best_name)

# %% [markdown]
### Итоговая проверка выбранной модели и постоянного класса
# У каждого произведения один голос: усредняются вероятности фрагментов,
# затем берётся argmax. Test не используется для настройки признаков.

# %%
lit_pred = lit_best.transform(lit_test).cache()
lit_test_metrics, lit_test_frame, lit_test_works = lit_scores(lit_pred)
lit_test_frame.to_csv(OUT / 'literature_test_predictions.csv',index=False)
lit_test_works.to_csv(OUT / 'literature_test_works.csv',index=False)
lit_majority = int(lit_fragments.query("split == 'train'").label.value_counts().sort_index().idxmax())
lit_baseline = dict(fragment_accuracy=accuracy_score(lit_test_frame.label,np.full(len(lit_test_frame),lit_majority)),
 fragment_macro_f1=f1_score(lit_test_frame.label,np.full(len(lit_test_frame),lit_majority),average='macro',labels=range(3),zero_division=0),
 work_accuracy=accuracy_score(lit_test_works.label,np.full(len(lit_test_works),lit_majority)),
 work_macro_f1=f1_score(lit_test_works.label,np.full(len(lit_test_works),lit_majority),average='macro',labels=range(3),zero_division=0))
display(pd.DataFrame([{'model':lit_best_name,**lit_test_metrics},{'model':'constant',**lit_baseline}]).round(4))
cm=confusion_matrix(lit_test_works.label,lit_test_works.prediction,labels=range(3))
fig,ax=plt.subplots(figsize=(6,5));ax.imshow(cm)
for i in range(3):
    for j in range(3):ax.text(j,i,str(cm[i,j]),ha='center',va='center',color='red')
ax.set_xticks(range(3),AUTHOR_NAMES);ax.set_yticks(range(3),AUTHOR_NAMES)
ax.set_xlabel('Предсказанный автор');ax.set_ylabel('Истинный автор')
ax.set_title('Literature — матрица ошибок по произведениям test')
show_plot('literature_confusion')
display(Markdown('Ячейки считают произведения: длинный роман не получает большего веса. '
                 'Малое число test-произведений у Гоголя и Тургенева делает оценку чувствительной к одному тексту.'))
lit_cv = next(s for s in lit_best.stages if isinstance(s,CountVectorizerModel))
terms = lit_pred.select(F.explode(lit_cv.getInputCol()).alias('term'))
known = spark.createDataFrame([(s,) for s in lit_cv.vocabulary],['term'])
lit_oov = terms.join(F.broadcast(known),'term','left_anti').count()/max(terms.count(),1)
lit_zero = lit_pred.filter(nnz('features') == 0).count()
print('OOV:',lit_oov,'Нулевых векторов:',lit_zero)
lit_error_frame = lit_test_frame.query('label != prediction').merge(
    lit_fragments[['row_id','text']],on='row_id').head(8)
lit_error_frame['excerpt'] = lit_error_frame.text.str.slice(0,220)
lit_error_frame.drop(columns='text').to_csv(OUT / 'literature_errors.csv',index=False)
display(lit_error_frame[['work_group','label','prediction','excerpt']])
error_notes=pd.read_csv(ROOT/'literature_error_notes.csv')
assert len(lit_error_frame)>=5
assert set(error_notes.row_id)==set(lit_error_frame.row_id)
display(lit_error_frame[['row_id','work_group','label','prediction']].merge(error_notes,on='row_id'))
for row in lit_error_frame.merge(error_notes,on='row_id').itertuples():
    display(Markdown(f'**Фрагмент {row.row_id}, {row.work_group}: '
                     f'{AUTHOR_NAMES[int(row.label)]} → {AUTHOR_NAMES[int(row.prediction)]}.** '
                     f'Начало: «{row.excerpt}…». {row.analysis}'))
display(Markdown('Ошибки проверяются на самостоятельных test-произведениях. '
                 'Короткий фрагмент может содержать преимущественно диалог, имена персонажей или нейтральное описание. '
                 'Общая тематика и разговорная лексика сближают авторов. Усреднение вероятностей уменьшает отдельные '
                 'колебания, но может закрепить систематическую ошибку на всём произведении.'))

# %% [markdown]
### Контраст коэффициентов и сохранение полной цепочки
# Для интерпретации используется фиксированная LR_TFIDF_KEEP: Чехов против Гоголя.
# Это веса условной модели корпуса, а не причинная мера авторского стиля.

# %%
lit_lr = lit_models['LR_TFIDF_KEEP']
lit_lr_cv = next(s for s in lit_lr.stages if isinstance(s,CountVectorizerModel))
weights = lit_lr.stages[-1].coefficientMatrix.toArray()
contrast=weights[0]-weights[1]
indices=np.r_[np.argsort(contrast)[:10],np.argsort(contrast)[-10:]]
coef=pd.DataFrame({'term':np.array(lit_lr_cv.vocabulary)[indices],'contrast':contrast[indices]}).sort_values('contrast')
coef.to_csv(OUT / 'literature_coefficients.csv',index=False)
fig,ax=plt.subplots(figsize=(7,6));ax.barh(coef.term,coef.contrast);ax.axvline(0,color='black',lw=1)
ax.set_xlabel('w(Чехов) − w(Гоголь)');ax.set_title('Literature — контраст LR TF–IDF')
show_plot('literature_coefficients')
model_path=ROOT/'models'/'pr6'/'author_pipeline'
lit_best.write().overwrite().save(str(model_path))
lit_loaded=PipelineModel.load(str(model_path))
probe=lit_test.orderBy('row_id').limit(8)
original=lit_best.transform(probe).orderBy('row_id').select('prediction',vector_to_array('probability')).collect()
restored=lit_loaded.transform(probe).orderBy('row_id').select('prediction',vector_to_array('probability')).collect()
assert all(a[0]==b[0] and np.allclose(a[1],b[1]) for a,b in zip(original,restored))

# %% [markdown]
### Цепи Маркова одного автора, только из train-произведений
# Сохраняются словоформы и пунктуация. Предложения и произведения не склеиваются.
# Переходы считаются NGram и groupBy в Spark. Генератор поддерживает первый
# и второй порядок, seed, температуру, backoff к короткому контексту и BOS.

# %%
MARKOV_AUTHOR='Чехов'
train_groups=set(lit_units.query("split == 'train' and author == @MARKOV_AUTHOR").work_group)
markov_works=[w for w in lit_works if w['work_group'] in train_groups]
markov_records=[]
for work in markov_works:
    for index,sentence in enumerate(re.split(r'(?<=[.!?])\s+|[\r\n]+',work['text'])):
        words=re.findall(MARKOV_PATTERN,sentence.lower())
        if 3<=len(words)<=80:
            markov_records.append((work['work_group'],index,words))
lit_sentences=spark.createDataFrame(markov_records,['work_group','sentence_id','words']).cache()
lit_edges=count_transitions(lit_sentences,1).unionByName(count_transitions(lit_sentences,2)).cache()
lit_edges.write.mode('overwrite').parquet(str(OUT/'literature_markov_edges'))
assert lit_edges.count()<=500000
lit_edge_records=[r.asDict() for r in lit_edges.collect()]
(OUT/'literature_markov_edges.json').write_text(json.dumps(lit_edge_records,ensure_ascii=False),encoding='utf-8')
lit_chain=build_chain(lit_edge_records)
generated=[]
for order in [1,2]:
    for seed in [7,42,101]:
        generated.append(dict(order=order,seed=seed,prompt='',**generate(lit_chain,order=order,seed=seed)))
known_context='он' if (1,('он',)) in lit_chain else next(key[1][-1] for key in sorted(lit_chain) if key[0]==1 and key[1][0] not in ['<BOS>'])
for prompt in [known_context,'несуществующийконтекстъ']:
    generated.append(dict(order=2,seed=42,prompt=prompt,**generate(lit_chain,prompt=prompt,order=2,seed=42)))
assert generate(lit_chain,seed=42)==generate(lit_chain,seed=42)
eos_probe=build_chain([dict(order=1,context='<BOS>',next='<EOS>',count=1)])
limit_probe=build_chain([dict(order=1,context='<BOS>',next='слово',count=1),dict(order=1,context='слово',next='слово',count=1)])
assert generate(eos_probe,order=1)['stopped_by']=='eos'
assert generate(limit_probe,order=1,max_tokens=5)['stopped_by']=='max_tokens'
assert generate(limit_probe,order=1,max_tokens=5)['generated_tokens']==5
pd.DataFrame(generated).to_csv(OUT/'literature_generated.csv',index=False)
display(pd.DataFrame(generated))
for row in generated:
    display(Markdown(f'**Порядок {row["order"]}, seed={row["seed"]}, '
                     f'контекст «{row["prompt"] or "BOS"}».** {row["text"]} '
                     f'Длина: {row["generated_tokens"]}; остановка: {row["stopped_by"]}; '
                     f'backoff: {row["backoffs"]}.'))
options=lit_chain[(1,(known_context,))]
total=sum(c for _,c in options);top=sorted(options,key=lambda x:(-x[1],x[0]))[:12]
fig,ax=plt.subplots(figsize=(7,4.5));ax.barh([w for w,c in top][::-1],[c/total for w,c in top][::-1])
ax.set_xlabel(f'P(следующий токен | {known_context})');ax.set_ylabel('Продолжение')
ax.set_title('Цепь первого порядка — train-произведения Чехова')
show_plot('literature_markov')
display(Markdown('Вероятности нормированы по всем продолжениям, а не только показанным. '
                 'Второй порядок сохраняет более длинные локальные сочетания, но чаще сталкивается с неизвестным контекстом. '
                 'Backoff позволяет продолжать текст, не создавая понимания сюжета или смысла.'))

# %% [markdown]
## Выводы
# Групповое разбиение исключает попадание фрагментов одного произведения в разные
# части. Различаются оценка фрагментов и равновесная оценка произведений.
# BoW сохраняет счётчики, TF–IDF уменьшает вес общих токенов; удаление стоп-слов
# может убирать и полезные признаки манеры автора. Имена, темы, время написания
# и остаточные особенности изданий остаются возможными объяснениями качества,
# поэтому результат не доказывает распознавание чистого стиля.
# Марковская генерация воспроизводит локальные сочетания и зависит от порядка,
# обучающего корпуса и seed. Она не является диалоговой языковой моделью.

# %%
lit_config=dict(best_model=lit_best_name,author_labels=AUTHOR_LABELS,seed=SEED,
    split='SHA256(work_group), author-stratified 60/20/20',fragment_words=300,
    fragment_step=300,max_train_fragments_per_work=50,model_reload_equal=True,
    test=lit_test_metrics,baseline=lit_baseline,oov=lit_oov,zero_vectors=lit_zero,
    markov_author=MARKOV_AUTHOR,markov_train_works=sorted(train_groups),
    markov_sentences=len(markov_records),markov_edges=len(lit_edge_records),
    generator_reproducible=True,eos_and_limit_tests=True)
(OUT/'literature_config.json').write_text(json.dumps(lit_config,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(OUT/'figures.json').write_text(json.dumps(figure_records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Самостоятельная часть завершена. Все контрольные проверки пройдены.')
spark.stop()
