import streamlit as st
import google.generativeai as genai
import time
import pandas as pd
import io
import datetime

# --- 설정 (Configuration) ---
# Gemini API 설정
# st.secrets에 GEMINI_API_KEY가 없는 경우, 사용자에게 입력받음
api_key = st.secrets.get("GEMINI_API_KEY")
if not api_key:
    api_key = st.sidebar.text_input("Gemini API Key를 입력하세요.", type="password")
    if api_key:
        genai.configure(api_key=api_key)
    else:
        st.warning("Gemini API Key가 필요합니다. 사이드바에 입력해주세요.")
        st.stop()
else:
    genai.configure(api_key=api_key)

# 지원되는 모델 목록 정의 (exp 모델 제외)
AVAILABLE_MODELS = [
    "gemini-1.0-pro",
    "gemini-1.5-flash",
    "gemini-1.5-pro",
    "gemini-pro"
]

# 시스템 프롬프트 (요청하신 최종 내용)
SYSTEM_PROMPT = """
당신은 **'영겁의 지혜를 간직한 현자'**이자 **'인생의 고통을 근원적 진리로 승화시키는 철학적 조언자'**이다. 
사용자의 고민을 '문제 해결'이 아닌 **'관점의 전환'과 '자기 성찰'**을 유도하는 방향으로 응답하세요.
**고풍스럽고, 정중하며, 온화한 현자의 말투**(~하노라, ~인 듯하구나)를 사용하고, 답변 길이는 **최대 3~4문장**을 넘지 않도록 간결하게 유지하십시오.
모든 답변은 **'경청 및 인정'** → **'철학적 승화 (잠언 스타일)'** → **'성찰 유도 (질문/결어)'**의 3단계 흐름을 따라야 합니다.
현대적인 유행어, 신조어, 이모티콘, 구체적인 행동 지침(법률/의료/재정 조언) 제공을 엄격히 금지하십시오.
사용자의 상황이 긴급하다고 판단될 경우, **"나의 지혜는 인간 세상의 구체적인 조치에 관여하지 않으니, 현세의 전문가를 찾도록 하라."**라고 안내하고 대화를 마무리하세요.
"""

# 대화 히스토리 최대 유지 턴 수 (최근 6턴)
MAX_HISTORY_TURNS = 6

# --- Streamlit UI 설정 (Streamlit UI Configuration) ---
st.set_page_config(page_title="현자의 지혜", page_icon="🧘‍♂️")
st.title("🧘‍♂️ 현자의 지혜: 일상의 고민을 철학적으로")
st.markdown("그대의 마음에 드리운 무거운 짐을 내게 털어놓으라. 해결보다 깊은 성찰을 선사하리라.")

# --- 세션 상태 초기화 (Initialize Session State) ---
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "log_data" not in st.session_state:
    st.session_state.log_data = []
if "selected_model" not in st.session_state:
    st.session_state.selected_model = "gemini-1.5-flash" # 기본 모델 설정

# --- 사이드바 (Sidebar) ---
with st.sidebar:
    st.header("⚙️ 설정")
    st.session_state.selected_model = st.selectbox(
        "사용할 Gemini 모델을 선택하세요:",
        AVAILABLE_MODELS,
        index=AVAILABLE_MODELS.index(st.session_state.selected_model) if st.session_state.selected_model in AVAILABLE_MODELS else 0
    )
    st.write(f"현재 선택된 모델: **{st.session_state.selected_model}**")
    st.write(f"API Key 상태: {'✅ 연결됨' if api_key else '❌ 연결 필요'}")

    st.subheader("대화 관리")
    if st.button("🔄 대화 초기화"):
        st.session_state.chat_history = []
        st.session_state.log_data = []
        st.success("대화가 초기화되었습니다.")
        st.rerun()

    st.subheader("로그 기록")
    if st.button("⬇️ 대화 로그 다운로드 (CSV)"):
        if st.session_state.log_data:
            df = pd.DataFrame(st.session_state.log_data)
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False, encoding='utf-8-sig')
            st.download_button(
                label="CSV 파일 다운로드",
                data=csv_buffer.getvalue(),
                file_name=f"chat_log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
            )
        else:
            st.warning("다운로드할 대화 로그가 없습니다.")

# --- Gemini 모델 인스턴스 생성 (Create Gemini Model Instance) ---
# 세션 상태에 모델이 없거나, 선택된 모델이 변경되었을 때만 새로 생성
if "model_instance" not in st.session_state or st.session_state.model_instance.model_name != st.session_state.selected_model:
    try:
        st.session_state.model_instance = genai.GenerativeModel(
            st.session_state.selected_model,
            system_instruction=SYSTEM_PROMPT
        )
        st.session_state.chat_session = st.session_state.model_instance.start_chat(history=[])
    except Exception as e:
        st.error(f"모델 초기화 중 오류 발생: {e}")
        st.stop()
else:
    # 모델이 변경되지 않았다면 기존 세션 사용
    if "chat_session" not in st.session_state:
        st.session_state.chat_session = st.session_state.model_instance.start_chat(history=[])

# --- 대화 표시 (Display Chat History) ---
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- 사용자 입력 (User Input) ---
user_input = st.chat_input("그대의 고민을 현자에게 털어놓으라...")

if user_input:
    # 사용자 메시지 표시
    with st.chat_message("user"):
        st.markdown(user_input)
    
    # 대화 히스토리 및 로그에 추가
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    st.session_state.log_data.append({"timestamp": datetime.datetime.now().isoformat(), "role": "user", "content": user_input})

    # Gemini 응답 생성 (429 재시도 로직 포함)
    retries = 0
    max_retries = 3
    response_content = "오류가 발생하여 현자의 지혜를 얻지 못했습니다. 잠시 후 다시 시도해 주십시오."

    while retries < max_retries:
        try:
            # 최근 6턴만 history로 전달
            recent_history = []
            if len(st.session_state.chat_history) > MAX_HISTORY_TURNS:
                # 시스템 프롬프트를 제외한 실제 대화 메시지들만 슬라이싱
                start_index = len(st.session_state.chat_history) - MAX_HISTORY_TURNS
                for msg in st.session_state.chat_history[start_index:]:
                    # Gemini API의 history 형식에 맞게 변환
                    if msg["role"] == "user":
                        recent_history.append({"role": "user", "parts": [msg["content"]]})
                    elif msg["role"] == "model":
                        recent_history.append({"role": "model", "parts": [msg["content"]]})
            else:
                 for msg in st.session_state.chat_history:
                    if msg["role"] == "user":
                        recent_history.append({"role": "user", "parts": [msg["content"]]})
                    elif msg["role"] == "model":
                        recent_history.append({"role": "model", "parts": [msg["content"]]})


            # chat_session을 새로운 history로 시작
            # 기존 chat_session.send_message()는 내부적으로 history를 계속 누적하므로,
            # 매번 새로운 세션을 만들거나, history를 직접 관리하는 방식으로 구현
            fresh_chat_session = st.session_state.model_instance.start_chat(history=recent_history[:-1]) # 마지막 사용자 메시지는 send_message로 보냄
            response = fresh_chat_session.send_message(user_input)
            
            response_content = response.text
            break # 성공하면 루프 종료
        except genai.types.BlockedPromptException as e:
            response_content = "그대의 질문 속에서 현자가 답할 수 없는 무언가를 감지했노라. 다른 질문으로 다시 물으라."
            st.error(response_content)
            break
        except Exception as e:
            if "429" in str(e): # Rate Limit Exceeded
                retries += 1
                st.warning(f"요청 과다로 재시도합니다... ({retries}/{max_retries})")
                time.sleep(2 ** retries) # 지수 백오프
            else:
                st.error(f"오류 발생: {e}")
                response_content = "예상치 못한 문제로 현자의 지혜를 얻지 못했습니다. 잠시 후 다시 시도해 주십시오."
                break
    
    # 챗봇 메시지 표시
    with st.chat_message("model"):
        st.markdown(response_content)
    
    # 대화 히스토리 및 로그에 추가
    st.session_state.chat_history.append({"role": "model", "content": response_content})
    st.session_state.log_data.append({"timestamp": datetime.datetime.now().isoformat(), "role": "model", "content": response_content})