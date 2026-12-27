/* koreanstocks account and billing settings (public values only; secrets live in the ks-api worker)
   Fill these in when the delegate reports them:
     api           ks-api worker address, e.g. "https://ks-api.example.workers.dev"
     google        Google OAuth client ID (....apps.googleusercontent.com)
     paddleEnv     "sandbox" while testing, "production" after Paddle approves the account
     paddleToken   Paddle client-side token (test_... or live_...)
     priceMonthly  Paddle price id for USD 19 a month (pri_...)
     priceYearly   Paddle price id for USD 190 a year (pri_...)
     guestCheckout true lets visitors pay before signing in (Google sign in with the same email afterwards turns Elite on).
                   Turn it on only after the ks-api worker in cloudflare/ks-api-worker.js (p:<email> pending subscriptions) is deployed.
   While paddleEnv is "sandbox", checkout opens only for the owner's browser (?internal=1), and free-plan limits are not enforced. */
window.KS_CFG = {
  api: "https://ks-api.harold08.workers.dev",
  google: "170256044884-lp3lghgnc39njqu95sdmlmtadet4dpov.apps.googleusercontent.com",
  paddleEnv: "sandbox",
  paddleToken: "test_9da6472feab993a7da214e86f80",
  priceMonthly: "pri_01maav2fp4jayfbr6p29rzdxjd",
  priceYearly: "pri_01maav3qvcy5apvjtb7wwgwfz1",
  monthly: 19,
  yearly: 190,
  guestCheckout: false
};
