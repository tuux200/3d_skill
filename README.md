# 3d_skill — генерация 3D-моделей по промту (text/image → 3D → KOMPAS-3D)

Скилл для [opencode](https://opencode.ai), который генерирует 3D-модель по
текстовому описанию (или по фото) **без локальной GPU** и экспортирует файлы,
которые открывает **КОМПАС-3D**: `STL` (рекомендуется), `OBJ`, `PLY`, `GLB`
и опционально `STEP`.

Внутри используется облачный Hugging Face Space на ZeroGPU, поэтому мощная
видеокарта не нужна — достаточно интернета.

---

## Содержание

- [Как это работает](#как-это-работает)
- [Требования](#требования)
- [Установка на Linux (Ubuntu / Debian)](#установка-на-linux-ubuntu--debian)
- [Установка на Linux (Arch / Manjaro)](#установка-на-linux-arch--manjaro)
- [Установка на Windows 10/11](#установка-на-windows-1011)
- [Подключение к opencode](#подключение-к-opencode)
- [Использование](#использование)
- [Форматы и КОМПАС-3D](#форматы-и-компас-3d)
- [Устранение неполадок](#устранение-неполадок)
- [Структура репозитория](#структура-репозитория)
- [Атрибуция](#атрибуция)

---

## Как это работает

```
текст ──► Z-Image-Turbo ──► картинка ──► TRELLIS.2-4B ──► GLB
                                                   │
                                  trimesh ─────────┤
                                                   ├─► STL / OBJ / PLY / GLB
                                  OpenCascade (OCP)└─► STEP (опционально)
```

| Этап | Модель / инструмент |
|------|---------------------|
| Промт → изображение | **Tongyi-MAI/Z-Image-Turbo** (внутри Space) |
| Изображение → 3D-меш | **Microsoft TRELLIS.2-4B** (`microsoft/TRELLIS.2-4B`) |
| Fallback (если TRELLIS недоступен) | **OpenAI Shap-E** |
| Конвертация форматов | `trimesh` + OpenCascade (`cadquery-ocp`) |

Основной Space: `prithivMLmods/TRELLIS.2-Text-to-3D`.
Fallback-Space: `hysts/Shap-E`.

> Нейросети крутятся на серверах Hugging Face (ZeroGPU). Локально выполняется
> только скачивание результата и конвертация форматов.

---

## Требования

- **Python 3.12** (рекомендуется; для `cadquery-ocp` есть готовые колёса).
  Python 3.10+ тоже подойдёт, но на 3.13/3.14 колесо `cadquery-ocp` может
  отсутствовать — тогда пропустите `--step` или поставьте Python 3.12 через `uv`.
- **git**.
- **Интернет** до `huggingface.co` и `*.hf.space`.
- **Токен Hugging Face** — желательно (бесплатная квота ZeroGPU больше, запросы
  стабильнее). Получить: <https://huggingface.co/settings/tokens> (тип *Read*).
- `uv` — опционально, но настоятельно рекомендуется (сам скачает Python 3.12).

---

## Установка на Linux (Ubuntu / Debian)

```bash
# 1. Базовые пакеты
sudo apt update
sudo apt install -y git python3 python3-venv curl

# 2. uv (рекомендуется)
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"      # или перезапустите терминал

# 3. Клонируем сразу в каталог скиллов opencode
git clone https://github.com/tuux200/3d_skill.git "$HOME/.agents/skills/3d-gen"

# 4. Ставим зависимости (создаст .venv и поставит Python 3.12)
cd "$HOME/.agents/skills/3d-gen"
./install.sh
```

Если `uv` ставить не хотите, `install.sh` автоматически откатится на
`python3 -m venv` + `pip` (но тогда нужен Python 3.12 в системе, иначе
`--step` может не работать).

Проверка:

```bash
"$HOME/.agents/skills/3d-gen/scripts/run.sh" --help
```

---

## Установка на Linux (Arch / Manjaro)

```bash
# 1. Базовые пакеты
sudo pacman -S --needed git python curl

# 2. uv: из репозитория или установщиком
sudo pacman -S --needed uv
# если пакета нет:
# curl -LsSf https://astral.sh/uv/install.sh | sh && source "$HOME/.local/bin/env"

# 3. Клонируем в каталог скиллов
git clone https://github.com/tuux200/3d_skill.git "$HOME/.agents/skills/3d-gen"
cd "$HOME/.agents/skills/3d-gen"

# 4. Зависимости
./install.sh
```

> В Arch системный Python часто 3.13/3.14. `install.sh` через `uv` сам
> скачает **Python 3.12** в `.venv`, поэтому ничего вручную ставить не нужно.

Проверка:

```bash
"$HOME/.agents/skills/3d-gen/scripts/run.sh" --help
```

---

## Установка на Windows 10/11

Рекомендуемый способ — **PowerShell** (не cmd). Вариант через **WSL2** тоже
работает и повторяет инструкцию для Ubuntu.

### Вариант A. winget (проще всего)

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id astral-sh.uv -e
```

Закройте и снова откройте PowerShell, затем:

```powershell
git clone https://github.com/tuux200/3d_skill.git "$env:USERPROFILE\.agents\skills\3d-gen"
cd "$env:USERPROFILE\.agents\skills\3d-gen"
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Проверка:

```powershell
.\scripts\run.ps1 --help
```

### Вариант B. Вручную

1. Установите [Git for Windows](https://git-scm.com/download/win).
2. Установите [Python 3.12](https://www.python.org/downloads/windows/) —
   **обязательно** отметьте *“Add python.exe to PATH”*.
3. (Опционально) установите `uv`:
   ```powershell
   powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```
4. Клонируйте и установите:
   ```powershell
   git clone https://github.com/tuux200/3d_skill.git "$env:USERPROFILE\.agents\skills\3d-gen"
   cd "$env:USERPROFILE\.agents\skills\3d-gen"
   .\install.ps1
   ```

> В Windows используйте **`scripts\run.ps1`**, а не `run.sh` (последний — для
> bash/WSL/Git Bash). Если PowerShell блокирует скрипты:
> `Set-ExecutionPolicy -Scope Process Bypass`.

### Вариант C. WSL2 (Ubuntu)

```bash
sudo apt update && sudo apt install -y git python3 python3-venv curl
curl -LsSf https://astral.sh/uv/install.sh | sh && source "$HOME/.local/bin/env"
git clone https://github.com/tuux200/3d_skill.git "$HOME/.agents/skills/3d-gen"
cd "$HOME/.agents/skills/3d-gen" && ./install.sh
```

---

## Подключение к opencode

opencode автоматически находит скиллы в каталоге `~/.agents/skills/<имя>/SKILL.md`
(глобально) или в `.agents/skills/` внутри проекта.

Если вы клонировали репозиторий сразу в `~/.agents/skills/3d-gen`, **ничего
дополнительно подключать не нужно** — просто перезапустите opencode или
начните новую сессию, и скилл `3d-gen` появится в списке.

Расположение по ОС:

| ОС | Путь скилла |
|----|-------------|
| Linux / macOS | `~/.agents/skills/3d-gen` |
| Windows | `%USERPROFILE%\.agents\skills\3d-gen` |

Если репозиторий уже склонирован в другое место, сделайте симлинк (Linux):

```bash
ln -s /путь/к/3d_skill "$HOME/.agents/skills/3d-gen"
```

или на Windows (PowerShell, от администратора):

```powershell
New-Item -ItemType SymbolicLink `
  -Path "$env:USERPROFILE\.agents\skills\3d-gen" `
  -Target "C:\путь\к\3d_skill"
```

Проверить, что скилл виден, можно в opencode: команда/меню скиллов или просто
попросите агента «сгенерируй 3D модель …» — он должен подхватить `3d-gen`.

### Токен Hugging Face

Linux/macOS:

```bash
export HF_TOKEN="hf_xxxxxxxxxxxxxxxxx"       # разово
echo 'export HF_TOKEN="hf_xxxxxxxxxxxxxxxxx"' >> ~/.bashrc   # навсегда
```

Windows PowerShell:

```powershell
$env:HF_TOKEN = "hf_xxxxxxxxxxxxxxxxx"        # только для текущего окна
setx HF_TOKEN "hf_xxxxxxxxxxxxxxxxx"          # навсегда (новые окна)
```

Также скрипт сам читает токен из `~/.cache/huggingface/token`, если вы
выполняли `hf auth login`.

---

## Использование

### Linux / macOS

```bash
~/.agents/skills/3d-gen/scripts/run.sh "кружка с ручкой" \
  --out ~/3д/generated --name mug --size-mm 100 --step
```

### Windows PowerShell

```powershell
& "$env:USERPROFILE\.agents\skills\3d-gen\scripts\run.ps1" `
  "кружка с ручкой" --out "$env:USERPROFILE\3d\generated" --name mug --size-mm 100 --step
```

### Универсально (напрямую через venv)

```bash
# Linux
~/.agents/skills/3d-gen/.venv/bin/python \
  ~/.agents/skills/3d-gen/scripts/generate3d.py "робот-игрушка" --out ./out --step

# Windows
& "$env:USERPROFILE\.agents\skills\3d-gen\.venv\Scripts\python.exe" `
  "$env:USERPROFILE\.agents\skills\3d-gen\scripts\generate3d.py" "робот-игрушка" --out .\out --step
```

### Параметры

| Флаг | Описание |
|------|----------|
| `PROMPT` | текстовое описание модели |
| `--image PATH` | восстановить 3D по готовой картинке вместо промта |
| `--out DIR` | каталог вывода (по умолчанию `./output`) |
| `--name NAME` | имя файлов без расширения (по умолчанию `model`) |
| `--size-mm N` | масштаб: длинная сторона = N мм (`0` — не масштабировать; по умолчанию `100`) |
| `--faces N` | упростить меш до N треугольников (`0` — не трогать) |
| `--step` | дополнительно сохранить `STEP` |
| `--step-faces N` | число треугольников для STEP (по умолчанию `5000`) |
| `--resolution {512,1024,1536}` | воксельное разрешение TRELLIS.2 (по умолчанию `1024`) |
| `--seed N` | зерно генерации (`0` — случайное) |
| `--backend {auto,trellis,shap-e}` | `auto` = TRELLIS, при ошибке Shap-E |
| `--keep-glb-source` | не удалять промежуточный GLB из кэша Space |

Результат: `<name>.glb`, `<name>.stl`, `<name>.obj`, `<name>.ply` и, при
`--step`, `<name>.step`.

### Примеры

```bash
# простая модель
./scripts/run.sh "низкополигональный робот" --out ./out --name robot

# по фотографии
./scripts/run.sh --image ./photo.jpg --out ./out --name from_photo --size-mm 150

# быстрый вариант без TRELLIS (меньше квоты, ниже качество)
./scripts/run.sh "яблоко" --backend shap-e --out ./out --name apple

# только STL, полный размер, без упрощения
./scripts/run.sh "подставка для телефона" --out ./out --name stand --size-mm 120 --faces 0
```

---

## Форматы и КОМПАС-3D

- **STL — самый надёжный путь.** В КОМПАС-3D: `Файл → Открыть` (или
  `Вставка → Импорт`) → выберите `.stl`. Это полигональная (сеточная) модель.
- **STEP** тоже импортируется (`Файл → Открыть`), но это **тесселированная**
  оболочка, а не параметрическое тело. Файл получается крупным — держите
  `--step-faces` в пределах 5000–10000.
- **OBJ / PLY / GLB** — для 3D-просмотра, печати, Blender и т.п.
- **Нативный `.m3d` / `.c3d` здесь не создаётся.** Его умеет сохранять только
  полная КОМПАС-3D. Установленный **КОМПАС-3D Viewer** может открыть/импортировать
  STL/STEP, но сохранить `.m3d` не может. Чтобы получить `.m3d`: откройте STL
  в полной КОМПАС-3D и сделайте `Файл → Сохранить как → *.m3d`.
- **Масштаб.** STL не хранит единицы. По умолчанию длинная сторона
  масштабируется в **100 мм**; измените через `--size-mm`.

---

## Устранение неполадок

**`You have exceeded your free ZeroGPU quota`**
Бесплатная квота ZeroGPU на аккаунте закончилась. Варианты:
подождать, использовать `--backend shap-e` (квота не нужна), или оформить
Hugging Face PRO. Убедитесь, что задан `HF_TOKEN`.

**`Bad credentials` / `401` при обращении к Space**
Проверьте токен: <https://huggingface.co/settings/tokens>. Токен должен быть
типа *Read* и активен.

**`uv: command not found`**
Перезапустите терминал или выполните `source "$HOME/.local/bin/env"`.

**Не ставится `cadquery-ocp` (STEP)**
Скорее всего, у вас Python 3.13/3.14. Поставьте Python 3.12 через `uv`
(`./install.sh` делает это сам) либо просто не используйте `--step` — STL
достаточно для КОМПАС-3D.

**PowerShell не запускает `install.ps1`**
`Set-ExecutionPolicy -Scope Process Bypass` и повторите, либо запускайте через
`powershell -ExecutionPolicy Bypass -File .\install.ps1`.

**Модель слишком маленькая/большая в КОМПАС-3D**
Задайте `--size-mm` (например, `--size-mm 150`) и перегенерируйте/переэкспортируйте.

**STEP-файл огромный**
Уменьшите `--step-faces` (например, `--step-faces 3000`) или используйте STL.

**Долго / очередь на Space**
TRELLIS.2 на ZeroGPU может ждать в очереди 1–3 минуты. Это нормально. Для
быстрого черновика используйте `--backend shap-e`.

---

## Структура репозитория

```
3d_skill/
├── SKILL.md              # манифест скилла для opencode
├── README.md             # этот файл
├── install.sh            # установка на Linux/macOS
├── install.ps1           # установка на Windows
├── .gitignore
└── scripts/
    ├── generate3d.py     # основной CLI
    ├── requirements.txt  # зависимости Python
    ├── run.sh            # обёртка для Linux/macOS
    └── run.ps1           # обёртка для Windows
```

---

## Атрибуция

Проект лишь оркестрирует сторонние модели и библиотеки:

- **TRELLIS.2** — Microsoft (`microsoft/TRELLIS.2-4B`).
- **Z-Image-Turbo** — Tongyi-MAI (`Tongyi-MAI/Z-Image-Turbo`).
- **Shap-E** — OpenAI.
- **trimesh**, **OpenCascade / cadquery-ocp**, **gradio_client**.

Условия использования сгенерированных моделей определяются лицензиями
соответствующих моделей — см. их карточки на Hugging Face.
