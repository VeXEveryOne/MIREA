"""Build the supplied PyTorch demonstration and completed CIFAR-10 assignment."""
from pathlib import Path
import json
import re
import textwrap
import nbformat as nbf

ROOT = Path(__file__).resolve().parent
ASSIGNMENT = ROOT.parents[1] / 'ml_labs' / 'assignment'


def md(text):
    return nbf.v4.new_markdown_cell(textwrap.dedent(text).strip())


def code(text):
    return nbf.v4.new_code_cell(textwrap.dedent(text).strip())


def main():
    cells = [md('''
        # Практическая работа №7 — PyTorch: от тензоров к CNN
        Албахтин И.В., группа ИНБО-12-23. Преподаватель: Приходько Н.А.
        Дата выполнения: 06.12.2026.

        Выполнены демонстрация из предоставленного блокнота и самостоятельная CNN
        для CIFAR-10, вариант 1: самолёт, автомобиль, корабль.
        Методичка не задаёт способ назначения варианта; сохранён вариант шаблона.
        Размеры самостоятельной выборки взяты из методички: по 1500/300/300
        изображений каждого класса, всего 4500/900/900. Исправлены две опечатки
        шаблона, где указаны 1500 объектов суммарно и 100 тестовых объектов класса.
    '''), code('''
        from pathlib import Path
        import json, hashlib, platform, sys
        from datetime import datetime, timezone
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from IPython.display import display, Image as DisplayImage, Markdown
        ROOT = Path.cwd()
        DATA = ROOT / 'data' / 'vision'
        OUT = ROOT / 'results' / 'pr7'
        MODELS = ROOT / 'models' / 'pr7'
        for directory in [DATA, OUT, MODELS]:
            directory.mkdir(parents=True, exist_ok=True)
        figure_records = []
        def show_plot(key):
            fig = plt.gcf()
            titles = [ax.get_title() for ax in fig.axes if ax.get_title()]
            caption = '; '.join(titles) or {'cifar_errors':'Первые три ошибочных изображения CIFAR-10'}.get(key,key)
            for ax in fig.axes:
                ax.set_title('')
            fig.tight_layout()
            path = OUT / (key + '.png')
            fig.savefig(path, dpi=160, bbox_inches='tight')
            display(DisplayImage(filename=str(path)))
            display(Markdown(f'<p class="figure-caption">Рисунок {len(figure_records)+1} – {caption}</p>'))
            figure_records.append(dict(file=path.name, caption=caption))
            plt.close(fig)
        print('Дата запуска:', datetime.now(timezone.utc).isoformat())
        print('Python:', sys.version.split()[0], 'ОС:', platform.platform())
    ''')]
    demo = nbf.read(ASSIGNMENT / 'Практика_7_PyTorch_от_тензоров_к_CNN.ipynb', as_version=4)
    for i, original in enumerate(demo.cells):
        cell = nbf.from_dict(json.loads(json.dumps(original)))
        if cell.cell_type == 'markdown':
            cell.source = cell.source.replace('## Источники', '## Источники демонстрации')
            cell.source = cell.source.replace('practice8_data', 'data/vision')
            cell.source = cell.source.replace('Откройте `Практика_8_Самостоятельная_CIFAR10.ipynb`.',
                                              'Самостоятельная часть CIFAR-10 выполнена ниже в этом блокноте.')
            cell.source = re.sub(r'(?s)(## Самостоятельная работа\n).*?(?=\n## Вопросы)',
                r'\1\nСамостоятельная часть CIFAR-10 выполнена ниже в этом блокноте: '
                'вариант 1, собственный Dataset, CNN и пять эпох обучения. '
                'Разбиение, история, тестовая матрица и ошибочные изображения сохранены вместе с демонстрацией.\n',
                cell.source)
        if cell.cell_type == 'code':
            cell.outputs = []
            cell.execution_count = None
            cell.source = cell.source.replace('practice8_data', 'data/vision')
            cell.source = cell.source.replace('plt.show()', f"show_plot('demo_{i:03d}')")
            cell.source = cell.source.replace('"bloodmnist_comparison.csv"', 'OUT / "bloodmnist_comparison.csv"')
            cell.source = cell.source.replace('"bloodmnist_cnn_weights.pt"', 'MODELS / "bloodmnist_cnn_weights.pt"')
            if i == 20:
                cell.source += '\nassert torch.allclose(Y_manual, Y_layer)'
            if i == 22:
                cell.source += '\nassert sum(p.numel() for p in layer.parameters()) == 8'
            if i == 34:
                cell.source += '\nassert torch.allclose(regression[0].weight.grad.squeeze(), manual_dw)\nassert torch.allclose(regression[0].bias.grad.squeeze(), manual_db)'
            if i == 36:
                cell.source += '\nassert torch.allclose(regression[0].weight, w_expected)\nassert torch.allclose(regression[0].bias, b_expected)'
            if i == 45:
                cell.source += '\nassert torch.allclose(manual_loss, loss)'
            if i == 81:
                cell.source += '\nassert torch.allclose(normalized, manual_normalized, atol=1e-6)'
            if i == 83:
                cell.source += '\nassert torch.allclose(evaluated, manual_eval, atol=1e-6)'
            compile(cell.source, f'demo_{i}', 'exec')
        cells.append(cell)
    cells.extend([md('''
        ## Сохранение результатов демонстрации
        Сохраняются результаты пятой эпохи. Время измерено на CPU данного запуска;
        оно зависит от оборудования, нагрузки и реализации операторов.
    '''), code('''
        mnist_history.to_csv(OUT / 'mnist_history.csv', index=False)
        linear_history.to_csv(OUT / 'blood_linear_history.csv', index=False)
        cnn_history.to_csv(OUT / 'blood_cnn_history.csv', index=False)
        pd.DataFrame({'source_index': mnist_train.indices, 'split': 'train'}).to_csv(OUT / 'mnist_train_indices.csv', index=False)
        pd.DataFrame({'source_index': mnist_valid.indices, 'split': 'valid'}).to_csv(OUT / 'mnist_valid_indices.csv', index=False)
        pd.DataFrame({'source_index': train_indices, 'label': blood_train_labels[train_indices]}).to_csv(OUT / 'blood_train_indices.csv', index=False)
        pd.DataFrame({'label': mnist_answers, 'prediction': mnist_predictions}).to_csv(OUT / 'mnist_test_predictions.csv', index=False)
        for name, predictions in blood_predictions.items():
            key = 'linear' if name == 'Линейная' else 'cnn'
            pd.DataFrame({'label': blood_test_labels, 'prediction': predictions}).to_csv(OUT / f'blood_{key}_test_predictions.csv', index=False)
        torch.save(mnist_model.cpu().state_dict(), MODELS / 'mnist_linear.pt')
        torch.save(blood_linear.cpu().state_dict(), MODELS / 'blood_linear.pt')
        print('Демонстрация сохранена: MNIST, BloodMNIST Linear и CNN.')
    '''), md('''
        ## Самостоятельная работа — CIFAR-10, вариант 1
        Три класса исходной задачи перекодируются в 0, 1, 2. Разбиение делается
        до обучения; параметры после пятой эпохи используются для единственного
        итогового теста. Проверочная часть используется только для наблюдения
        за обучением. Архитектура и число эпох заданы заранее.
    '''), code('''
        import numpy as np
        import pandas as pd
        import torch
        from torch import nn, optim
        from torch.utils.data import Dataset, DataLoader
        from torchvision import datasets, transforms
        from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, ConfusionMatrixDisplay
        from time import perf_counter
        torch.set_num_threads(2)
        torch.manual_seed(42)
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        variant = 1
        selected_classes = [0, 1, 8]
        class_names = ['Самолёт', 'Автомобиль', 'Корабль']
        label_map = {original: new for new, original in enumerate(selected_classes)}
        display(pd.DataFrame({'Исходный код': selected_classes, 'Новый код': range(3), 'Класс': class_names}))
        cifar_transform = transforms.Compose([
            transforms.Resize((28, 28), antialias=True),
            transforms.ToTensor(),
            transforms.Normalize((.5, .5, .5), (.5, .5, .5))])
        cifar_train_source = datasets.CIFAR10(root=str(DATA), train=True, download=True, transform=cifar_transform)
        cifar_test_source = datasets.CIFAR10(root=str(DATA), train=False, download=True, transform=cifar_transform)
    '''), md('''
        ### Отбор изображений и отсутствие пересечения
        Для каждого класса индексы исходного train переставлены генератором seed=42;
        первые 1500 идут в train, следующие 300 — в valid. Из исходного test
        независимо выбираются 300 изображений. Индексы сохраняются вместе
        с названием исходной части, поскольку номера train и test независимы.
    '''), code('''
        rng = np.random.default_rng(42)
        cifar_indices = {'train': [], 'valid': [], 'test': []}
        for old_label in selected_classes:
            shuffled = rng.permutation(np.flatnonzero(np.asarray(cifar_train_source.targets) == old_label))
            cifar_indices['train'].extend(shuffled[:1500].tolist())
            cifar_indices['valid'].extend(shuffled[1500:1800].tolist())
            candidates = np.flatnonzero(np.asarray(cifar_test_source.targets) == old_label)
            cifar_indices['test'].extend(rng.permutation(candidates)[:300].tolist())
        assert not set(cifar_indices['train']) & set(cifar_indices['valid'])
        split_rows = []
        for split, indices in cifar_indices.items():
            source = cifar_test_source if split == 'test' else cifar_train_source
            for index in indices:
                split_rows.append(dict(split=split, source='test' if split == 'test' else 'train',
                                       source_index=index, original_label=source.targets[index], label=label_map[source.targets[index]]))
        cifar_split = pd.DataFrame(split_rows)
        cifar_split.to_csv(OUT / 'cifar_split.csv', index=False)
        counts = pd.crosstab(cifar_split['label'], cifar_split['split'])
        display(counts)
        assert counts['train'].tolist() == [1500] * 3
        assert counts['valid'].tolist() == counts['test'].tolist() == [300] * 3
    '''), md('''
        ### Dataset, DataLoader и формы пакета
        Dataset хранит исходный набор и отобранные индексы, а при чтении переводит
        метку в локальный диапазон. Преобразование изображения уже выполнено
        исходным CIFAR10 и повторно не применяется. Перемешивается только train.
    '''), code('''
        class CifarSubset(Dataset):
            def __init__(self, source, indices, mapping):
                self.source, self.indices, self.mapping = source, list(indices), dict(mapping)
            def __len__(self):
                return len(self.indices)
            def __getitem__(self, index):
                image, label = self.source[self.indices[index]]
                return image, self.mapping[label]
        cifar_train = CifarSubset(cifar_train_source, cifar_indices['train'], label_map)
        cifar_valid = CifarSubset(cifar_train_source, cifar_indices['valid'], label_map)
        cifar_test = CifarSubset(cifar_test_source, cifar_indices['test'], label_map)
        cifar_train_loader = DataLoader(cifar_train, batch_size=128, shuffle=True, num_workers=0,
                                       generator=torch.Generator().manual_seed(42))
        cifar_valid_loader = DataLoader(cifar_valid, batch_size=256, shuffle=False, num_workers=0)
        cifar_test_loader = DataLoader(cifar_test, batch_size=256, shuffle=False, num_workers=0)
        images, labels = next(iter(cifar_train_loader))
        print('Пакет:', images.shape, images.dtype, labels.shape, labels.dtype)
        assert images.shape == (128, 3, 28, 28) and images.dtype == torch.float32
        assert labels.dtype == torch.long and labels.min() >= 0 and labels.max() <= 2
    '''), md('''
        ### CNN с тремя выходами
        Два свёрточных блока с BatchNorm и MaxPool выделяют локальные признаки.
        Размер карты уменьшается 28 → 14 → 7. Последний Linear возвращает три
        логита. Softmax перед CrossEntropyLoss не используется.
    '''), code('''
        torch.manual_seed(42)
        cifar_model = nn.Sequential(
            nn.Conv2d(3, 16, 3, padding=1, bias=False), nn.BatchNorm2d(16), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(16, 32, 3, padding=1, bias=False), nn.BatchNorm2d(32), nn.ReLU(), nn.MaxPool2d(2),
            nn.Flatten(), nn.Linear(32 * 7 * 7, 3)).to(device)
        cifar_model.eval()
        current = torch.zeros(1, 3, 28, 28, device=device)
        shape_rows = []
        with torch.no_grad():
            for index, layer in enumerate(cifar_model):
                current = layer(current)
                shape_rows.append(dict(layer=index, type=type(layer).__name__, shape=list(current.shape),
                                       parameters=sum(p.numel() for p in layer.parameters())))
        cifar_shapes = pd.DataFrame(shape_rows)
        display(cifar_shapes)
        cifar_shapes.to_json(OUT / 'cifar_shapes.json', orient='records', indent=2)
        cifar_parameters = sum(p.numel() for p in cifar_model.parameters())
        print('Обучаемых параметров:', cifar_parameters)
        assert current.shape == (1, 3)
    '''), md('''
        ### Пять полных эпох обучения и проверка valid
        Внутри обучения выполняются zero_grad → forward → loss → backward → step.
        Затем включается eval и no_grad для valid; обновления параметров на valid
        отсутствуют. Все пять эпох выполняются без досрочной остановки.
    '''), code('''
        cifar_loss = nn.CrossEntropyLoss()
        cifar_optimizer = optim.Adam(cifar_model.parameters(), lr=.001)
        cifar_history_rows = []
        for epoch in range(1, 6):
            cifar_model.train()
            started = perf_counter()
            loss_sum = 0.
            for images, labels in cifar_train_loader:
                images, labels = images.to(device), labels.to(device)
                cifar_optimizer.zero_grad()
                logits = cifar_model(images)
                loss = cifar_loss(logits, labels)
                loss.backward()
                cifar_optimizer.step()
                loss_sum += loss.item() * len(labels)
            train_seconds = perf_counter() - started
            cifar_model.eval()
            correct = 0
            with torch.no_grad():
                for images, labels in cifar_valid_loader:
                    correct += (cifar_model(images.to(device)).argmax(1).cpu() == labels).sum().item()
            cifar_history_rows.append(dict(epoch=epoch, train_loss=loss_sum / len(cifar_train),
                                           valid_accuracy=correct / len(cifar_valid), train_seconds=train_seconds))
            print(cifar_history_rows[-1])
        cifar_history = pd.DataFrame(cifar_history_rows)
        cifar_history.to_csv(OUT / 'cifar_history.csv', index=False)
        assert cifar_history.epoch.tolist() == [1, 2, 3, 4, 5]
        torch.save(cifar_model.cpu().state_dict(), MODELS / 'cifar_epoch5.pt')
    '''), md('### Точность valid по эпохам'), code('''
        display(cifar_history.round(4))
        plt.figure(figsize=(7, 3.5))
        plt.plot(cifar_history.epoch, cifar_history.valid_accuracy, 'o-')
        plt.xticks(range(1, 6)); plt.ylim(0, 1)
        plt.xlabel('Эпоха'); plt.ylabel('Accuracy на valid')
        plt.title('CIFAR-10 — проверка после каждой эпохи')
        show_plot('cifar_history')
        jumps = cifar_history.valid_accuracy.diff()
        biggest = jumps.abs().idxmax()
        display(Markdown(f'Наибольшее изменение accuracy между эпохами {biggest} и {biggest+1}: '
                         f'{jumps[biggest]:+.4f}. Значение получено на фиксированных 900 valid-изображениях; '
                         'пять эпох не доказывают сходимость или устойчивость при других seed.'))
    '''), md('''
        ### Итоговый тест параметров пятой эпохи
        Состояние, включая статистики BatchNorm, сравнивается до и после test.
        Метрики и вероятности сохраняются для независимого пересчёта.
    '''), code('''
        cifar_model.to(device).eval()
        before_test = {k: v.detach().cpu().clone() for k, v in cifar_model.state_dict().items()}
        cifar_answers, cifar_predictions, cifar_probabilities = [], [], []
        with torch.no_grad():
            for images, labels in cifar_test_loader:
                logits = cifar_model(images.to(device))
                cifar_answers.extend(labels.tolist())
                cifar_predictions.extend(logits.argmax(1).cpu().tolist())
                cifar_probabilities.extend(logits.softmax(1).cpu().tolist())
        assert all(torch.equal(value, cifar_model.state_dict()[key].cpu()) for key, value in before_test.items())
        cifar_answers, cifar_predictions = np.array(cifar_answers), np.array(cifar_predictions)
        cifar_scores = dict(accuracy=accuracy_score(cifar_answers, cifar_predictions),
                            macro_f1=f1_score(cifar_answers, cifar_predictions, average='macro', zero_division=0),
                            baseline_accuracy=1/3, test_objects=len(cifar_answers), epoch=5,
                            parameters=cifar_parameters, eval_state_unchanged=True)
        print(cifar_scores)
        saved_predictions = pd.DataFrame({'source_index': cifar_indices['test'], 'label': cifar_answers,
                                          'prediction': cifar_predictions})
        saved_predictions[['p0', 'p1', 'p2']] = np.array(cifar_probabilities)
        saved_predictions.to_csv(OUT / 'cifar_test_predictions.csv', index=False)
        fig, ax = plt.subplots(figsize=(6, 5))
        ConfusionMatrixDisplay.from_predictions(cifar_answers, cifar_predictions, labels=range(3),
                                               display_labels=class_names, ax=ax, colorbar=False)
        ax.set_xlabel('Предсказанный класс'); ax.set_ylabel('Истинный класс')
        ax.set_title('CIFAR-10 — матрица ошибок на 900 изображениях test')
        show_plot('cifar_confusion')
    '''), md('### Первые три ошибочные классификации'), code('''
        cifar_errors = np.flatnonzero(cifar_answers != cifar_predictions)[:3]
        error_rows = []
        if len(cifar_errors):
            fig, axes = plt.subplots(1, len(cifar_errors), figsize=(9, 3), squeeze=False)
            for ax, index in zip(axes[0], cifar_errors):
                image, true_label = cifar_test[int(index)]
                ax.imshow((image * .5 + .5).permute(1, 2, 0).clamp(0, 1).numpy())
                ax.set_xticks([]); ax.set_yticks([])
                ax.set_xlabel(f'{class_names[true_label]} → {class_names[cifar_predictions[index]]}')
                error_rows.append(dict(test_index=int(index), source_index=cifar_indices['test'][index],
                                       label=int(true_label), prediction=int(cifar_predictions[index])))
            fig.suptitle('')
            show_plot('cifar_errors')
        else:
            print('Ошибок на test нет.')
        pd.DataFrame(error_rows).to_csv(OUT / 'cifar_errors.csv', index=False)
        # Загруженная модель должна воспроизводить ответы пятой эпохи.
        restored = nn.Sequential(
            nn.Conv2d(3,16,3,padding=1,bias=False),nn.BatchNorm2d(16),nn.ReLU(),nn.MaxPool2d(2),
            nn.Conv2d(16,32,3,padding=1,bias=False),nn.BatchNorm2d(32),nn.ReLU(),nn.MaxPool2d(2),
            nn.Flatten(),nn.Linear(32*7*7,3))
        restored.load_state_dict(torch.load(MODELS / 'cifar_epoch5.pt', map_location='cpu', weights_only=True))
        restored.eval()
        with torch.no_grad():
            batch, _ = next(iter(cifar_test_loader))
            assert torch.allclose(restored(batch), cifar_model.cpu()(batch), atol=1e-6)
        summary = dict(variant=variant, classes=selected_classes, class_names=class_names,
                       split_sizes={k:len(v) for k,v in cifar_indices.items()}, cifar=cifar_scores,
                       torch=torch.__version__, torchvision=torchvision.__version__,
                       python=platform.python_version(), os=platform.platform(),
                       device=str(device), cpu_threads=torch.get_num_threads(),
                       mnist_accuracy=accuracy_score(mnist_answers, mnist_predictions),
                       blood=comparison.to_dict('records'), checkpoint_reload_equal=True)
        (OUT / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\\n', encoding='utf-8')
        (OUT / 'figures.json').write_text(json.dumps(figure_records, ensure_ascii=False, indent=2)+'\\n', encoding='utf-8')
        display(Markdown(f'Итоговая accuracy CNN на CIFAR-10: **{cifar_scores["accuracy"]:.4f}**, '
                         f'macro-F1: **{cifar_scores["macro_f1"]:.4f}**. '
                         'Матрица и показанные ошибки характеризуют именно этот вариант и разбиение. '
                         'Пять эпох и один seed не позволяют обобщить результат на другие варианты.'))
        cm = confusion_matrix(cifar_answers, cifar_predictions, labels=range(3))
        off_diagonal = cm.copy()
        np.fill_diagonal(off_diagonal, 0)
        true_class, predicted_class = np.unravel_index(off_diagonal.argmax(), off_diagonal.shape)
        display(Markdown(f'Самое частое направление ошибки: **{class_names[true_class]} → '
                         f'{class_names[predicted_class]}**, {int(cm[true_class,predicted_class])} изображений. '
                         'Рассмотренные ошибки остаются в итоговой метрике; модель по ним не настраивается.'))
    '''), md('''
        ## Источники самостоятельной работы
        1. Предоставленные методичка «Практическая работа №7» и два блокнота-шаблона.
        2. [PyTorch: Dataset и DataLoader](https://docs.pytorch.org/tutorials/beginner/basics/data_tutorial.html).
        3. [PyTorch: цикл оптимизации](https://docs.pytorch.org/tutorials/beginner/basics/optimization_tutorial.html).
        4. BloodMNIST, MedMNIST v2: https://zenodo.org/records/10519652.
        5. CIFAR-10: https://www.cs.toronto.edu/~kriz/cifar.html.
    ''')])
    nb = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'name':'python3','display_name':'Python 3','language':'python'},
                                                'language_info':{'name':'python'}})
    with (ROOT / 'Practice_7.ipynb').open('w',encoding='utf-8',newline='\n') as stream:
        nbf.write(nb,stream)
    print('Built', len(cells), 'cells;', sum(c.cell_type == 'code' for c in cells), 'code cells')


if __name__ == '__main__':
    main()
