<template>
  <div class="login-page">
    <!-- 背景装饰 -->
    <div class="bg-scene">
      <div class="bg-mountain bg-mountain-far"></div>
      <div class="bg-mountain bg-mountain-mid"></div>
      <div class="bg-mountain bg-mountain-near"></div>
      <div class="bg-road"></div>
      <div class="bg-stars">
        <span v-for="i in 20" :key="i" class="star" :style="starStyle(i)"></span>
      </div>
    </div>

    <div class="login-container fade-in">
      <!-- 品牌 -->
      <div class="brand">
        <img class="brand-icon" src="/brand/aiyou-mark.png" alt="爱游" />
        <h1 class="brand-name">爱游</h1>
        <p class="brand-slogan">你的自驾出行 AI 副驾驶</p>
      </div>

      <!-- 登录卡片 -->
      <div class="login-card">
        <n-form ref="formRef" :model="form" :rules="rules">
          <n-form-item path="phone" label="手机号">
            <n-input
              v-model:value="form.phone"
              placeholder="请输入手机号"
              maxlength="11"
              size="large"
            />
          </n-form-item>
          <n-form-item path="code" label="验证码">
            <div style="display: flex; gap: 8px; width: 100%">
              <n-input
                v-model:value="form.code"
                placeholder="请输入验证码"
                maxlength="6"
                size="large"
                style="flex: 1"
              />
              <n-button
                size="large"
                @click="sendCode"
                :disabled="countdown > 0"
                :type="countdown > 0 ? 'default' : 'primary'"
                style="min-width: 120px"
              >
                {{ countdown > 0 ? `${countdown}s 后重发` : '获取验证码' }}
              </n-button>
            </div>
          </n-form-item>
          <n-button
            type="primary"
            block
            size="large"
            @click="handleLogin"
            :loading="loading"
            style="margin-top: 8px; height: 48px; font-size: 16px; border-radius: 10px"
          >
            启程出发
          </n-button>
        </n-form>
      </div>

      <p class="login-footer">登录即代表同意《用户协议》和《隐私政策》</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '@/api'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const countdown = ref(0)

const form = reactive({ phone: '', code: '' })
const rules = {
  phone: { required: true, message: '请输入手机号', trigger: 'blur' },
  code: { required: true, message: '请输入验证码', trigger: 'blur' },
}

function starStyle(i: number) {
  return {
    left: `${(i * 37) % 100}%`,
    top: `${(i * 23) % 60}%`,
    animationDelay: `${i * 0.3}s`,
  }
}

async function sendCode() {
  if (!form.phone) return
  await authApi.sendSms(form.phone)
  countdown.value = 60
  const timer = setInterval(() => {
    countdown.value--
    if (countdown.value <= 0) clearInterval(timer)
  }, 1000)
}

async function handleLogin() {
  loading.value = true
  try {
    const { data } = await authApi.login(form.phone, form.code)
    userStore.setTokens(data.access_token, data.refresh_token)
    userStore.isLoggedIn = true
    const redirect = (router.currentRoute.value.query.redirect as string) || '/'
    router.push(redirect)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(180deg, #0c1445 0%, #1a2980 40%, #263f6a 70%, #3b5a3e 90%, #2d4a2d 100%);
  overflow: hidden;
}

/* ── 背景场景 ── */
.bg-scene {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.bg-mountain {
  position: absolute;
  bottom: 0;
  width: 100%;
  border-radius: 50% 50% 0 0;
}
.bg-mountain-far {
  height: 35%;
  background: linear-gradient(180deg, #1a3a5c, #1e4d6e);
  opacity: 0.5;
  transform: translateY(10%);
}
.bg-mountain-mid {
  height: 28%;
  background: linear-gradient(180deg, #1f4a3a, #1a3d2e);
  opacity: 0.6;
  transform: translateY(20%);
}
.bg-mountain-near {
  height: 18%;
  background: linear-gradient(180deg, #152e1f, #0f2318);
  opacity: 0.7;
  transform: translateY(30%);
}

.bg-road {
  position: absolute;
  bottom: 0;
  left: 50%;
  width: 4px;
  height: 60%;
  background: linear-gradient(180deg, transparent, rgba(255,255,255,0.15));
  transform: translateX(-50%);
}
.bg-road::after {
  content: '';
  position: absolute;
  bottom: 10%;
  left: 50%;
  width: 2px;
  height: 100%;
  transform: translateX(-50%);
  background: repeating-linear-gradient(
    0deg,
    rgba(255,107,53,0.6) 0px,
    rgba(255,107,53,0.6) 8px,
    transparent 8px,
    transparent 16px
  );
}

.bg-stars {
  position: absolute;
  inset: 0;
}
.star {
  position: absolute;
  width: 3px;
  height: 3px;
  background: #fff;
  border-radius: 50%;
  animation: pulse 3s ease-in-out infinite;
}

/* ── 内容 ── */
.login-container {
  position: relative;
  z-index: 10;
  width: 420px;
  max-width: 90vw;
}

.brand {
  text-align: center;
  margin-bottom: 36px;
}
.brand-icon {
  width: 72px;
  height: 72px;
  margin: 0 auto 16px;
  animation: fadeIn 0.6s ease;
}
.brand-icon svg {
  width: 100%;
  height: 100%;
}
.brand-name {
  font-size: 36px;
  font-weight: 800;
  color: #ffffff;
  margin: 0;
  letter-spacing: 4px;
}
.brand-slogan {
  font-size: 15px;
  color: rgba(255, 255, 255, 0.7);
  margin: 8px 0 0;
  letter-spacing: 1px;
}

.login-card {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  border-radius: 16px;
  padding: 32px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.login-footer {
  text-align: center;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.4);
  margin-top: 24px;
}
/* ── Brand v1 ── */
.login-page {
  min-height: 100svh;
  padding: 48px 20px;
  background:
    radial-gradient(circle at 12% 15%, rgba(102, 139, 104, 0.16), transparent 32%),
    radial-gradient(circle at 88% 86%, rgba(35, 76, 90, 0.10), transparent 30%),
    var(--color-bg);
}
.bg-scene { display: none; }
.login-container { width: min(100%, 430px); }
.brand { margin-bottom: 28px; }
.brand-icon {
  width: 88px;
  height: 88px;
  margin-bottom: 16px;
  object-fit: cover;
  border-radius: 24px;
  box-shadow: var(--shadow-md);
}
.brand-name {
  font-family: 'Noto Serif SC', 'Songti SC', serif;
  color: var(--color-text);
  font-size: 38px;
  font-weight: 600;
  letter-spacing: 0.16em;
}
.brand-slogan {
  margin-top: 8px;
  color: var(--color-text-secondary);
  font-size: 15px;
  letter-spacing: 0.04em;
}
.login-card {
  padding: 30px;
  background: rgba(251, 250, 246, 0.94);
  border: 1px solid var(--color-border-subtle);
  border-radius: 24px;
  box-shadow: 0 18px 50px rgba(24, 34, 28, 0.08);
  backdrop-filter: blur(16px);
}
.login-footer { color: var(--color-text-muted); line-height: 1.7; }
@media (max-width: 520px) {
  .login-page { padding: 28px 16px; }
  .login-card { padding: 24px 20px; }
  .brand-icon { width: 76px; height: 76px; border-radius: 20px; }
}
</style>
