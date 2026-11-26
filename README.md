# DILISAVE
DiliSave mak aplikasaun atu ajuda utilizadór jere finansas pesoál, rejista poupansa, kontrola rendimentu no gastu, no planeia objetivu finanseiru. Aplikasaun ne'e promove kultura rai osan no jestãu finanseira ne'ebé simples, seguru no eficiente.

# Arkivasaun Gastu no Poupa Osan

Aplikasaun web Django atu **rejista gastu no rendimentu, kontrola orsamentu fulan-fulan, hala'o meta poupa osan, no hasai relatóriu**. Dezeñu ba utilizadór individuál ne'ebé hakarak jere osan pesoál ho simples.

> Projetu hanesan ho app Android hanesan *Money Manager*, *Wallet* no *Spendee*, maibé iha versaun web ho Django.

## Fitur prinsipál

| Menu | Saida mak bele halo |
|---|---|
| **Dashboard** | Rezumu finanseiru jerál. |
| **Transaksaun** | Rejista, edita no hamoos gastu/rendimentu. Pesquiza no filtru dinámiku (la reload pájina). |
| **Kategoria** | Jere kategoria gastu no rendimentu. Kategoria ne'ebé iha transaksaun la bele hamoos. |
| **Orsamentu** | Define limite gastu kada kategoria kada fulan, hare progresu, no kopia orsamentu fulan antes. |
| **Meta Poupa Osan** | Kria meta ho alvu no data limite. Tau no foti osan, hare progresu no kalkula presiza poupa kada fulan. |
| **Relatóriu** | Filtra tuir períodu, hare grafiku, no **hasai ba PDF, Excel (.xlsx) no CSV**. |
| **Perfil** | Edita informasaun pesoál, troka password, hare estatístika konta, no hamoos konta. |
| **Autentikasaun** | Login (tema Neo Brutalism), logout, no registu. |

## Teknolojia

- **Python 3.10+** no **Django** (testa ho Django 6.1)
- **SQLite** (default)
- **openpyxl** (export Excel) no **reportlab** (export PDF)
- HTML + CSS + JavaScript vanilla (fetch/AJAX, `<dialog>`, SVG chart inline). La uza framework frontend no CDN

## Estrutura projetu

```
gastu_poupa/
├── manage.py
├── requirements.txt
├── config/                # settings, urls, wsgi/asgi
├── apps/
│   ├── accounts/          # login, registu, perfil, Profile model
│   ├── transactions/      # Category no Transaction
│   ├── budgets/           # Budget (limite kada kategoria kada fulan)
│   ├── savings/           # SavingsGoal no SavingsDeposit
│   └── reports/           # dashboard, relatóriu, export (services.py, exports.py)
└── templates/
    ├── base.html          # layout ho sidebar
    ├── accounts/
    ├── transactions/
    ├── budgets/
    ├── savings/
    └── reports/
```

Kada app fahe lójika kalkulu ba `services.py` (la iha views) atu bele uza fali.

## Modelu dadus

- **Category**: `user`, `name`, `type` (`expense` ka `income`). Úniku kada user + naran + tipu.
- **Transaction**: `user`, `category`, `type`, `amount`, `date`, `note`.
- **Budget**: `user`, `category`, `year`, `month`, `limit_amount`.
- **SavingsGoal**: `user`, `name`, `target_amount`, `deadline`, `color`, `note`.
- **SavingsDeposit**: `goal`, `kind` (tau/foti), `amount`, `date`, `note`.
- **Profile**: `user` (OneToOne), `phone`. Kria automatikamente ho signal bainhira user foun kria.

Dadus kada utilizadór seperadu: user ida la bele hare dadus user seluk.

## Oinsa instala no hala'o

```bash
# 1. Klona repositóriu
git clone <URL_REPOSITORIU>
cd gastu_poupa

# 2. Kria virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

# 3. Instala dependénsia
pip install -r requirements.txt

# 4. Kria database
python manage.py migrate

# 5. Kria konta admin (opsionál)
python manage.py createsuperuser

# 6. Hala'o servidór
python manage.py runserver
```

Loke `http://127.0.0.1:8000/`. Se seidauk login, sistema sei lori ba pájina login.

## Rota prinsipál

| URL | Fungsaun |
|---|---|
| `/` | Dashboard |
| `/transactions/` | Lista transaksaun |
| `/transactions/categories/` | Kategoria |
| `/budgets/` | Orsamentu |
| `/savings/` | Meta poupa osan |
| `/reports/` | Relatóriu (+ `/reports/export/csv/`, `/xlsx/`, `/pdf/`) |
| `/accounts/profile/` | Perfil |
| `/accounts/login/` | Login |
| `/admin/` | Django admin |

## Nota seguransa

- Hotu-hotu presiza login (`login_required`) no filtra dadus tuir user.
- Form uza CSRF token. AJAX haruka `X-CSRFToken`.
- Export CSV/Excel proteje husi *formula injection*.
- Hamoos konta presiza username no password. Superuser ikus la bele hamoos an.
- Antes deploy: troka `SECRET_KEY`, define `DEBUG = False` no `ALLOWED_HOSTS`, no uza database/servidór produsaun.

## Limitasaun atuál no ideia dezenvolvimentu

- [ ] Pájina registu (`templates/accounts/register.html`) seidauk kompletu
- [ ] Transaksaun rekorrente (hanesan rendimentu fulan-fulan)
- [ ] Konta/wallet barak (osan kaixa, banku, e-wallet)
- [ ] Alerta orsamentu bainhira uza liu 80% / 100%
- [ ] Foto resibu, dark mode, backup/restore dadus

## Autór

**Rivaldo**, estudante Engenharia Informatika, UNTL, Timor-Leste.

## Lisensa

Define lisensa (ezemplu: MIT) antes publika.
