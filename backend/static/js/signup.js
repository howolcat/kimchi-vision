// ==============================
// 회원가입 화면 (/acc/signup/)
// POST /acc/api/signup/ → 201 이면 로그인 화면으로 이동
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");

    async function acc_signup() {
        const username = usernameInput.value.trim();
        const password = passwordInput.value;

        if (!username || !password) {
            alert("ID와 PW를 입력해주세요.");
            return;
        }

        try {
            await api.post("/acc/api/signup/", { username, password });
            alert("회원가입이 완료되었습니다. 로그인해주세요.");
            location.href = "/acc/login/";
        } catch (error) {
            console.error("회원가입 실패:", error.response?.data || error);
            alert("회원가입 실패: " + com_get_error_message(error));   // 예: 이미 사용 중인 아이디입니다.
        }
    }

    document.getElementById("signupBtn").addEventListener("click", acc_signup);

    // PW 입력칸에서 Enter 키 → 회원가입
    passwordInput.addEventListener("keydown", function acc_signup_on_enter(e) {
        if (e.key === "Enter") {
            acc_signup();
        }
    });
});