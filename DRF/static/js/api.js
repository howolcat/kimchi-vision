// ------------------------------
// 브라우저에 저장한 JWT 지우기 (로그아웃 · 만료된 토큰)
// (login.js, auth.js 에서 같이 사용)
// ------------------------------
function clearTokens() {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
}

// ------------------------------
// 쿠키 값 읽기
// 예: getCookie("csrftoken")
// ------------------------------
function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split("; ") : [];

    for (const cookie of cookies) {
        const [key, ...rest] = cookie.split("=");
        if (key === name) {
            return decodeURIComponent(rest.join("="));
        }
    }
    return null;
}

// ------------------------------
// 공통 axios 인스턴스
// ------------------------------
const api = axios.create({
    timeout: 10000,
});

// ------------------------------
// 요청 인터셉터
// POST / PUT / PATCH / DELETE 요청에 CSRF 토큰 자동 첨부
// (로그인 후 csrftoken 값이 바뀌기 때문에 매번 쿠키에서 새로 읽습니다)
// ------------------------------
api.interceptors.request.use(function (config) {
     // JWT : 저장된 Access Token 을 헤더에 첨부 (auth.js 가 로그인할 때 저장)     
    const access = localStorage.getItem("access_token");                        
    if (access) {                                                               
        config.headers["Authorization"] = `Bearer ${access}`;                    
    }                                                                           

    const method = (config.method || "get").toLowerCase();

    if (!["get", "head", "options"].includes(method)) {
        const csrftoken = getCookie("csrftoken");
        if (csrftoken) {
            config.headers["X-CSRFToken"] = csrftoken;
        }
    }

    return config;
});

// ------------------------------
// 에러 응답에서 사람이 읽을 메시지 꺼내기
// 예: {"username": ["이미 사용 중인 아이디입니다."]} → "이미 사용 중인 아이디입니다."
// ------------------------------
function getErrorMessage(error) {
    const data = error.response?.data;

    if (!data) {
        return "서버에 연결할 수 없습니다.";
    }
    if (data.detail) {
        return data.detail;
    }

    const firstKey = Object.keys(data)[0];
    const value = data[firstKey];
    return Array.isArray(value) ? value[0] : JSON.stringify(data);
}

// ------------------------------
// 로그인 상태가 바뀌었다고 다른 JS 에 알리기
// auth.js 가 보내고 → inference.js 가 받아서 ② 버튼을 켜고 끔
// ------------------------------
function notifyAuthChanged(isAuthenticated, username = "") {
    document.dispatchEvent(
        new CustomEvent("auth:changed", {
            detail: { isAuthenticated, username },
        })
    );
}

// 전역으로 사용 가능하게 등록
window.api = api;
window.getErrorMessage = getErrorMessage;
window.notifyAuthChanged = notifyAuthChanged;

// ------------------------------
// 0~1 값을 % 로 표시
// 예: toPercent(0.9375) → "93.8%"
// (inference.js, history.js 에서 같이 사용)
// ------------------------------
function toPercent(value) {
    return `${(Number(value || 0) * 100).toFixed(1)}%`;
}