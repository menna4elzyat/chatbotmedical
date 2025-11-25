import streamlit as st
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from datetime import datetime, timedelta
import random

# قاعدة البيانات المزيفة للمواعيد
doctors = [
    {"name": "د. أحمد محمد", "specialty": "باطنة", "id": 1},
    {"name": "د. سارة علي", "specialty": "جلدية", "id": 2},
    {"name": "د. محمد خالد", "specialty": "أسنان", "id": 3},
    {"name": "د. فاطمة حسن", "specialty": "أطفال", "id": 4},
    {"name": "د. عمر سمير", "specialty": "عظام", "id": 5},
]

def generate_fake_schedule():
    slots = {}
    start_date = datetime.now().date()
    for i in range(14):
        date = start_date + timedelta(days=i)
        if date.weekday() >= 5:  # الجمعة والسبت إجازة
            continue
        slots[date.strftime("%Y-%m-%d")] = {}
        for doc in doctors:
            available_times = []
            for hour in ["10:00", "10:30", "11:00", "11:30", "12:00", "12:30", 
                        "14:00", "14:30", "15:00", "15:30", "16:00"]:
                if random.random() > 0.3:  # 70% توفر
                    available_times.append(hour)
            slots[date.strftime("%Y-%m-%d")][doc["name"]] = available_times
    return slots

schedule = generate_fake_schedule()
booked = {}

@tool
def get_available_appointments(specialty: str) -> str:
    """يجيب المواعيد المتاحة لتخصص معين"""
    result = f"المواعيد المتاحة لتخصص **{specialty}**:\n\n"
    found = False
    for date, doctors_dict in schedule.items():
        for doc in doctors:
            if doc["specialty"].lower() == specialty.lower():
                times = doctors_dict.get(doc["name"], [])
                if times:
                    found = True
                    result += f"📅 {date} - {doc['name']}\n"
                    result += "   ⏰ " + " | ".join(times) + "\n\n"
    if not found:
        return f"عذراً، لا توجد مواعيد متاحة حالياً لتخصص {specialty}"
    return result

@tool
def book_appointment(doctor_name: str, date: str, time: str, patient_name: str = "المريض") -> str:
    """يحجز ميعاد"""
    if date not in schedule:
        return "التاريخ ده مش موجود أو إجازة"
    if doctor_name not in schedule[date]:
        return "الدكتور ده مش موجود في اليوم ده"
    if time in schedule[date][doctor_name]:
        schedule[date][doctor_name].remove(time)
        booked.setdefault(date, {}).setdefault(doctor_name, []).append(f"{time} - {patient_name}")
        return f"✅ تم حجز الميعاد بنجاح!\n👨‍⚕️ الدكتور: {doctor_name}\n📅 التاريخ: {date}\n⏰ الساعة: {time}\nشكراً لثقتك فينا ❤️"
    else:
        return "الساعة دي محجوزة بالفعل، جربي ميعاد تاني"

# إعداد الموديل (حطي الكي بتاع Groq هنا)
GROQ_API_KEY = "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"  # غيريه بكي الحقيقي من console.groq.com

llm = ChatGroq(
    groq_api_key=GROQ_API_KEY,
    model_name="llama3-70b-8192",
    temperature=0.7
)

tools = [get_available_appointments, book_appointment]
llm_with_tools = llm.bind_tools(tools)

# واجهة Streamlit
st.set_page_config(page_title="مساعد طبي ذكي - منة", page_icon="🩺")
st.title("🩺 مساعد طبي ذكي + حجز مواعيد")
st.caption("مشروع تخرج منة - اسألي عن أي مرض أو حجز ميعاد")

if "messages" not in st.session_state:
    st.session_state.messages = [{
        "role": "assistant",
        "content": "مرحبا! أنا مساعدك الطبي الذكي 🧑‍⚕️\nممكن أجاوبك على أي سؤال طبي، أو أساعدك تحجزي ميعاد دكتور في ثواني.\nجربيني الحين!"
    }]

for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

if prompt := st.chat_input("اكتبي سؤالك هنا..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.chat_message("user").write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("بتفكر..."):
            response = llm_with_tools.invoke(prompt)

            if response.tool_calls:
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    args = tool_call["args"]
                    if tool_name == "get_available_appointments":
                        result = get_available_appointments.invoke(args)
                    elif tool_name == "book_appointment":
                        result = book_appointment.invoke(args)
                    st.markdown(result)
                    st.session_state.messages.append({"role": "assistant", "content": result})
            else:
                st.markdown(response.content)
                st.session_state.messages.append({"role": "assistant", "content": response.content})
