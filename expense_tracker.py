
import streamlit as st
import pandas as pd
from datetime import datetime
import plotly.express as px
import os
# Инициализация переменных состояния (session_state)
if "clear_confirm" not in st.session_state:
    st.session_state.clear_confirm = False
# Инициализация состояния для кнопки очистки
if "clear_confirm" not in st.session_state:
    st.session_state.clear_confirm = False

# ================== НАСТРОЙКИ ==================
st.set_page_config(
    page_title="💰 Трекер расходов",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("💰 Трекер расходов и доходов")
st.markdown("Удобный ежедневный учёт финансов")

DATA_FILE = "finance_data.csv"

# Загрузка данных
if os.path.exists(DATA_FILE):
    df = pd.read_csv(DATA_FILE)
    df['date'] = pd.to_datetime(df['date'])
else:
    df = pd.DataFrame(columns=['date', 'type', 'category', 'amount', 'description'])

# ================== БОКОВАЯ ПАНЕЛЬ ==================
with st.sidebar:
    st.header("➕ Добавить новую операцию")

    with st.form("add_form", clear_on_submit=True):
        date = st.date_input("Дата", value=datetime.today())

        trans_type = st.radio("Тип", ["Расход", "Доход"], horizontal=True)

        if trans_type == "Расход":
            categories = ["Еда и кафе", "Транспорт", "Жильё", "Коммуналка", "Супермаркет",
                          "Развлечения", "Одежда", "Здоровье", "Образование", "Другое"]
        else:
            categories = ["Зарплата", "Фриланс", "Инвестиции", "Подарки", "Другое"]

        category = st.selectbox("Категория", categories)
        amount = st.number_input("Сумма (₽)", min_value=1.0, step=10.0, format="%.2f")
        description = st.text_input("Комментарий (необязательно)")

        submitted = st.form_submit_button("✅ Добавить операцию")

        if submitted:
            if amount > 0:
                new_row = pd.DataFrame({
                    'date': [pd.to_datetime(date)],
                    'type': [trans_type],
                    'category': [category],
                    'amount': [amount],
                    'description': [description if description else ""]
                })
                df = pd.concat([df, new_row], ignore_index=True)
                df.to_csv(DATA_FILE, index=False)
                st.success(f"✅ Добавлено: {amount:,.0f} ₽ — {category}")
                st.rerun()
            else:
                st.error("Сумма должна быть больше 0")

# ================== ОСНОВНОЕ ОКНО ==================
col1, col2, col3 = st.columns(3)

total_income = df[df['type'] == "Доход"]['amount'].sum() if not df.empty else 0
total_expense = df[df['type'] == "Расход"]['amount'].sum() if not df.empty else 0
balance = total_income - total_expense

with col1:
    st.metric(label="Баланс", value=f"{balance:,.0f} ₽",
              delta=f"{balance:,.0f} ₽" if balance != 0 else None)
with col2:
    st.metric("Доходы за всё время", f"{total_income:,.0f} ₽")
with col3:
    st.metric("Расходы за всё время", f"{total_expense:,.0f} ₽")

st.divider()

# Фильтры
col_a, col_b = st.columns([3, 1])
with col_a:
    period = st.selectbox("Период", ["Все время", "Этот месяц", "Последние 30 дней"])
with col_b:
    view_type = st.radio("Показывать", ["Все", "Только расходы", "Только доходы"], horizontal=True)

# Применяем фильтры
filtered_df = df.copy()

if period == "Этот месяц":
    filtered_df = filtered_df[
        (filtered_df['date'].dt.month == datetime.now().month) &
        (filtered_df['date'].dt.year == datetime.now().year)
        ]
elif period == "Последние 30 дней":
    filtered_df = filtered_df[filtered_df['date'] >= pd.to_datetime(datetime.now()) - pd.Timedelta(days=30)]

if view_type == "Только расходы":
    filtered_df = filtered_df[filtered_df['type'] == "Расход"]
elif view_type == "Только доходы":
    filtered_df = filtered_df[filtered_df['type'] == "Доход"]

# График расходов
if not filtered_df.empty and not filtered_df[filtered_df['type'] == "Расход"].empty:
    st.subheader("📊 Распределение расходов по категориям")
    expense_data = filtered_df[filtered_df['type'] == "Расход"]

    fig = px.pie(expense_data,
                 names='category',
                 values='amount',
                 title="Расходы по категориям",
                 color_discrete_sequence=px.colors.sequential.Reds)
    st.plotly_chart(fig, use_container_width=True)

# Таблица операций
st.subheader("📋 История операций")
if not filtered_df.empty:
    display_df = filtered_df.copy()
    display_df['date'] = display_df['date'].dt.strftime('%d.%m.%Y')
    display_df = display_df.sort_values('date', ascending=False)

    display_df['Сумма'] = display_df.apply(
        lambda x: f"+ {x['amount']:,.0f} ₽" if x['type'] == "Доход" else f"- {x['amount']:,.0f} ₽", axis=1
    )

    st.dataframe(
        display_df[['date', 'type', 'category', 'Сумма', 'description']],
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Пока нет операций. Добавьте первую через боковую панель.")

# ================== ОЧИСТКА ВСЕХ ДАННЫХ ==================
st.divider()
st.subheader("⚠️ Опасная зона")

col_clear1, col_clear2 = st.columns([1, 3])

with col_clear1:
    if st.button("🗑️ Очистить все данные", type="secondary", use_container_width=True):
        st.session_state.clear_confirm = True

with col_clear2:
    if st.session_state.get("clear_confirm", False):
        st.warning("Вы уверены? Это действие **нельзя** отменить!")

        if st.button("✅ Да, удалить все данные навсегда", type="primary", use_container_width=True):
            # Полная очистка
            empty_df = pd.DataFrame(columns=['date', 'type', 'category', 'amount', 'description'])
            empty_df.to_csv(DATA_FILE, index=False)

            # Очищаем данные в памяти
            df = empty_df.copy()

            st.success("✅ Все данные успешно удалены!")
            st.balloons()  # красивый эффект

            # Сброс флага подтверждения
            st.session_state.clear_confirm = False
            st.rerun()

        if st.button("Отмена", use_container_width=True):
            st.session_state.clear_confirm = False
            st.rerun()
