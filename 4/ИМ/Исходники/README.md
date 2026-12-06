# Сборка отчёта ИМ

Готовый отчёт и PDF находятся в каталоге предмета; модели — в `../OmniNotation/`. `Основа_отчёта.docx` — сохранённый исходный документ для контролируемого преобразования. Его не заменять результатом работы `revise_report.py`: индексы исходных разделов и проверка сохранения титульного листа относятся к этой основе.

Python: `python-docx`, lxml, Pillow, pypdf. Node: внешний OmniNotation с `tsx` и комплектный `sharp`. Общий `tools/runtime.mjs` находит зависимости. `OMNINOTATION_ROOT` задаёт путь к внешнему репозиторию, `IM_MODEL_OUTPUT` — каталог пробных моделей.

Из корня MIREA запускать TypeScript через `node <OMNINOTATION_ROOT>/node_modules/tsx/dist/cli.mjs <путь_скрипта>`:

1. `build_idef0.mts` создаёт AS IS и TO BE; `build_report_uml.mts` — UML; `build_gantt.mts` — календарный план. `prepare_term_clean_models.mts` нормализует терминологию импортированных моделей. Сохраняются шесть проектов.
2. `apply_model_feedback.mts` вносит уточнения от 30.11.2026 в актуальные модели: принадлежность элементов нашей ИС, внешний Ozon, календарные даты и пересмотр бюджетного ограничения FURPS+. Запускать после генераторов шага 1. `build_print_idef0.mts` обновляет четыре листа IDEF0; `build_print_figures.mts` формирует остальные рисунки из актуальных моделей и выгружает даты в `OmniNotation/Календарный_план.json`. Результат — 13 PNG и SVG в `report_figures/`. Флаг `--uml-feedback` предназначен только для старых локальных правок ПР8–9; для актуального комплекта использовать полную сборку рисунков.
3. `revise_report.py` выполняет контролируемую переработку содержания, сметы и оформления. Пять аргументов обязательны: `--baseline`, `--figures`, `--models`, `--output`, `--working`.
4. `tools/export_coursework_word.ps1 -Documents <DOCX> -UpdateSource` обновляет содержание и поля и сохраняет PDF через Microsoft Word.
5. `tools/render_coursework.py <DOCX> <PDF> <папка> --dpi 110` создаёт страницы для визуальной проверки. Проверить все страницы, подписи, таблицы и согласованность рисунков с моделями до замены канонических файлов. После замены запустить `sync_final_outputs.py`: он сверяет 13 актуальных PNG и записывает относительные пути и SHA-256 моделей, PNG, SVG, DOCX и PDF в `../OmniNotation/Реестр_рисунков.json`.

Пример контролируемой сборки (из корня; Python/Node должны разрешаться в выбранном окружении):

```powershell
python 4/ИМ/Исходники/revise_report.py --baseline 4/ИМ/Исходники/Основа_отчёта.docx --figures 4/ИМ/OmniNotation/report_figures --models 4/ИМ/OmniNotation --output .cache/им/ИМ_АлбахтинИВ_Отчёт.docx --working .cache/им
./tools/export_coursework_word.ps1 -Documents "$PWD/.cache/им/ИМ_АлбахтинИВ_Отчёт.docx" -UpdateSource
python tools/render_coursework.py .cache/им/ИМ_АлбахтинИВ_Отчёт.docx .cache/им/ИМ_АлбахтинИВ_Отчёт.pdf .cache/им/pages --dpi 110
```

Генераторы моделей сами по себе не обновляют DOCX. Пробные сборки, журналы и изображения страниц не добавлять в Git.

## Локальные правки ПР8–9 от 16.11.2026

`apply_uml_feedback.py --input <текущий DOCX> --output <DOCX в .cache> --figures <report_figures>` заменяет две UC-схемы одной и обновляет рисунок последовательности с активациями, сохраняя диаграмму деятельности и остальной отчёт. Это преобразование также вызывается в конце полной сборки `revise_report.py`. После него обновить оглавление, экспортировать PDF и проверить вёрстку шагами 4–5.

## Уточнения UML, Ганта и сметы от 30.11.2026

После обновления моделей и рисунков `apply_review_feedback.py --input <текущий DOCX> --output <DOCX в .cache> --figures <report_figures> --models <OmniNotation> --working <папка в .cache>` применяет актуальные рисунки, даты и расчёты к текущему отчёту. Полная сборка `revise_report.py` вызывает то же преобразование после правок от 16.11.2026.

Прочие расходы — 20% начисленной оплаты труда, округление по этапам согласовано с общим итогом. Материалы — два сменных носителя копий по 8 000 руб., тестовые устройства и кабели 6 000 руб., расходные материалы и печать 2 000 руб.; это учебные плановые оценки. Денежный резерв 60 000 руб. сохранён отдельно. Все итоговые суммы, TCO, чувствительность и окупаемость пересчитываются. Перед сдачей обязательны шаги 4–5; каноническая пара заменяется только после проверки.

## Продолжение практиками 13–16

`defense_content.json` хранит содержание слайдов, тексты выступлений и источники двух докладов. `defense_assets/mirea.png` — эмблема из титульника текущего отчёта. `finish_practices.py` продолжает подготовленный отчёт 1–12 разделами 13–16 и создаёт два документа с текстами докладов. На вход передавать сохранённую копию отчёта 1–12 либо результат предыдущей стадии, а результат собирать в `.cache/`.

```powershell
& $imPython 4/ИМ/Исходники/finish_practices.py --baseline .cache/им/ИМ_АлбахтинИВ_Отчёт.docx --output .cache/им-13-16/documents
$imDocuments = Get-ChildItem .cache/им-13-16/documents -Filter '*.docx' | Select-Object -ExpandProperty FullName
./tools/export_coursework_word.ps1 -Documents $imDocuments -UpdateSource
```

`$imPython` и `$imNode` должны указывать на Python и Node комплектной среды. Для презентаций задать `CODEX_RUNTIME_ROOT` (каталог `dependencies`) и `PRESENTATIONS_SKILL_DIR` (актуальный установленный навык Presentations), затем:

```powershell
& $imNode --check 4/ИМ/Исходники/build_defense_slides.mjs
& $imNode 4/ИМ/Исходники/build_defense_slides.mjs .cache/им-13-16/slides
./4/ИМ/Исходники/export_defense.ps1 -SlidesDirectory .cache/им-13-16/slides/output -DocumentsDirectory .cache/им-13-16/documents -WorkingDirectory .cache/им-13-16/office
```

Скрипт презентаций использует `@oai/artifact-tool`, сохраняет редактируемые схемы, таблицы, графики и заметки, затем выполняет проверки перед записью результата в `output/`. `prepare_chart_workbooks.py` добавляет источник в таблицу данных графика. Скрипт Office экспортирует слайды через PowerPoint и создаёт требуемые заданием 16 версии `.ppt` и `.doc`; рабочие файлы пользователя не открываются и не заменяются.

После постраничного просмотра скопировать отчёт DOCX/PDF в корень ИМ, тексты в `Доклады/`, презентации PPTX/PDF в `Презентации/`, экспорты совместимости — в `Для_СДО/`. Обновить реестр `sync_final_outputs.py`. При повторной сборке выбирать новую временную папку, поскольку валидатор презентаций не перезаписывает готовый файл.
