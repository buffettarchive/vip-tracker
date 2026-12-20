/* koreanstocks account and billing settings (public values only; secrets live in the ks-api worker)
   Fill these in when the delegate reports them:
     api           ks-api worker address, e.g. "https://ks-api.example.workers.dev"
     google        Google OAuth client ID (....apps.googleusercontent.com)
     paddleEnv     "sandbox" while testing, "production" after Paddle approves the account
     paddleToken   Paddle client-side token (test_... or live_...)
     priceMonthly  Paddle price id for USD 19 a month (pri_...)
     priceYearly   Paddle price id for USD 190 a year (pri_...) */
window.KS_CFG = {
  api: "",
  google: "",
  paddleEnv: "sandbox",
  paddleToken: "",
  priceMonthly: "",
  priceYearly: "",
  monthly: 19,
  yearly: 190
};
