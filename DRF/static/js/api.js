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
// 응답 인터셉터
// Access Token 이 만료돼서 401 이 오면
// Refresh Token 으로 새 Access Token 을 받고 → 원래 요청을 1번만 다시 보냄
// ------------------------------
api.interceptors.response.use(
    function (response) {
        return response;  // 성공한 응답은 그대로 통과
    },
    async function (error) {
        const config = error.config;
        const refresh = localStorage.getItem("refresh_token");

        // 그대로 실패 처리하는 경우
        // - 401 이 아님 (403 권한 없음, 503 AI 서버 오류 등은 토큰 문제가 아님)
        // - 이미 1번 다시 보낸 요청 (_retry) → 무한 반복 방지
        // - Refresh Token 이 없음
        // - 토큰 발급 · 재발급 요청 자체 (로그인 실패 401 은 재발급 대상이 아님)
        if (
            error.response?.status !== 401 ||
            config._retry ||
            !refresh ||
            config.url.includes("/api/token/")
        ) {
            return Promise.reject(error);
        }

        config._retry = true;  // 이 요청은 1번 다시 보냈다는 표시

        try {
            // api 가 아닌 axios 로 보냄 → 이 인터셉터를 다시 타지 않음
            const response = await axios.post("/accounts/api/token/refresh/", { refresh });
            localStorage.setItem("access_token", response.data.access);

            // 원래 요청을 다시 보냄 (요청 인터셉터가 새 Access Token 을 헤더에 넣음)
            return api(config);
        } catch (refreshError) {
            // Refresh Token 도 만료 · 잘못됨 → 다시 로그인해야 함
            clearTokens();
            location.replace("/accounts/login/");
            return Promise.reject(error);
        }
    }
);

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
// 사용자가 정한 글자(파일명 등)를 HTML 에 넣기 전에 바꾸기 (XSS 방지)
// 예: escapeHtml("<b>a</b>") → "&lt;b&gt;a&lt;/b&gt;" → 화면에 <b>a</b> 글자 그대로 보임
// (history.js, inference.js 에서 같이 사용)
// ------------------------------
function escapeHtml(text) {
    return String(text)
        .replaceAll("&", "&amp;")   // & 를 가장 먼저 (뒤에서 만든 &lt; 의 & 가 다시 바뀌지 않게)
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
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