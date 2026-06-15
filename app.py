import streamlit as st
import pandas as pd
import plotly.express as px
import requests

# إعدادات الصفحة الأساسية
st.set_page_config(page_title="HR الموحد & نظام الإجازات", page_icon="📊", layout="wide")

# الروابط الخاصة بـ Webhooks الـ n8n (استبدلها بالروابط الحقيقية بعد تفعيل الـ Workflow)
LEAVE_WEBHOOK_URL = "https://refaatmohamed839.app.n8n.cloud/webhook/submit-leave" 

# ----------------- محاكاة لقرأة البيانات وقواعد البيانات (أو الربط المباشر بـ gspread) -----------------
@st.cache_data
def load_mock_data():
    # محاكاة البيانات بناءً على شيتات الـ Excel المرفوعة
    df_employees = pd.DataFrame({
        'الاسم': ['أحمد محمد', 'سارة أحمد', 'محمود علي', 'بنت الشناوي'],
        'الوظيفة': ['مهندس برمجيات', 'مدير تسويق', 'محاسب', 'مسئول HR'],
        'تاريخ التعيين': ['2024-01-15', '2023-05-10', '2025-02-01', '2022-11-01']
    })
    
    df_leaves = pd.DataFrame({
        'الاسم': ['أحمد محمد', 'سارة أحمد', 'محمود علي', 'بنت الشناوي'],
        'رصيد الاجازات الكلي': [21, 21, 21, 21],
        'عدد الايام المتبقيه من رصيد الاجازات': [15, 4, 19, 12]
    })
    return df_employees, df_leaves

df_emp, df_lv = load_mock_data()

# ----------------- تصميم الـ Tabs الرئيسية للـ Dashboard -----------------
tab1, tab2 = st.tabs(["📊 لوحة تحكم الـ HR", "🌴 بوابة تقديم الإجازات للموظفين"])

# --- Tab 1: لوحة تحكم الـ HR وعرض الإحصائيات الفورية ---
with tab1:
    st.markdown("<h2 style='text-align: right;'>📊 إحصائيات الموارد البشرية الشاملة</h2>", unsafe_allow_html=True)
    
    # بطاقات العرض الفورية (KPIs)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="👥 إجمالي الموظفين", value=len(df_emp))
    with col2:
        st.metric(label="🌴 أيام إجازة متبقية (كلي)", value=int(df_lv['عدد الايام المتبقيه من رصيد الاجازات'].sum()))
    with col3:
        low_balance_count = len(df_lv[df_lv['عدد الايام المتبقيه من رصيد الاجازات'] < 5])
        st.metric(label="⚠️ موظفين برصيد منخفض (< 5 أيام)", value=low_balance_count)

    st.markdown("---")
    
    # رسم بياني تفاعلي باستخدام Plotly لأرصدة الإجازات
    st.markdown("<h3 style='text-align: right;'>📈 حالة أرصدة إجازات الموظفين المتبقية</h3>", unsafe_allow_html=True)
    fig = px.bar(df_lv, x='الاسم', y='عدد الايام المتبقيه من رصيد الاجازات', 
                 title="رصيد الإجازات المتبقي لكل موظف", 
                 labels={'عدد الايام المتبقيه من رصيد الاجازات': 'الأيام المتبقية'},
                 color='عدد الايام المتبقيه من رصيد الاجازات', color_continuous_scale=px.colors.sequential.Teal)
    st.plotly_chart(fig, use_container_width=True)

    # عرض الجداول
    st.markdown("<h3 style='text-align: right;'>👥 قائمة البيانات الحالية</h3>", unsafe_allow_html=True)
    st.dataframe(df_emp, use_container_width=True)


# --- Tab 2: فورمة طلب الإجازة للموظف لتتصل بـ n8n ---
with tab2:
    st.markdown("<h2 style='text-align: right;'>🌴 نموذج طلب إجازة رسمي</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: right; color: gray;'>سيتم إرسال الطلب فوراً إلى الـ HR للمراجعة والموافقة عبر النظام المؤتمت</p>", unsafe_allow_html=True)
    
    with st.form(key="leave_form", clear_on_submit=True):
        # قائمة اختيار الموظف بناءً على البيانات المتواجدة في الشيت
        employee_name = st.selectbox("اختر اسمك من القائمة:", options=df_emp['الاسم'].tolist())
        
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("تاريخ بداية الإجازة:")
        with col2:
            end_date = st.date_input("تاريخ نهاية الإجازة:")
            
        days_requested = st.number_input("عدد الأيام المطلوبة:", min_value=1, max_value=30, value=1)
        leave_type = st.selectbox("نوع الإجازة:", options=["اعتيادي", "عارضة", "مرضي", "بدون مرتب"])
        reason = st.text_area("سبب الإجازة (اختياري):")
        
        submit_button = st.form_submit_button(label="🚀 إرسال طلب الإجازة وينتظر الموافقة")
        
        if submit_button:
            # تجهيز الـ Payload لإرسالها للـ Webhook في n8n
            payload = {
                "employee_name": employee_name,
                "start_date": str(start_date),
                "end_date": str(end_date),
                "days": int(days_requested),
                "leave_type": leave_type,
                "reason": reason
            }
            
            try:
                # إرسال البيانات فوراً لـ n8n
                response = requests.post(LEAVE_WEBHOOK_URL, json=payload)
                if response.status_code == 200:
                    st.success(f"✅ تم إرسال طلبك بنجاح يا {employee_name}! الطلب الآن قيد الانتظار لموافقة الـ HR.")
                else:
                    st.error("⚠️ تم إرسال الطلب لكن الـ Webhook واجه مشكلة في معالجة البيانات.")
            except Exception as e:
                st.error(f"❌ تعذر الاتصال بنظام الأتمتة n8n. تأكد من تشغيل الـ Workflow. التفاصيل: {e}")