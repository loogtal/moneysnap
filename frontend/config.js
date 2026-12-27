export const API_BASE_URL = "https://moneysnap-production.up.railway.app/api";

// Google OAuth Client ID แยกตามแพลตฟอร์ม (Google Cloud Console → Credentials)
// Android: package com.liserosaliz.moneysnap + SHA-1 จาก `eas credentials`
// iOS: bundle ID com.liserosaliz.moneysnap
// ใส่ค่าเดียวกันใน Railway ตัวแปร GOOGLE_CLIENT_IDS (คั่นด้วย ,)
export const GOOGLE_ANDROID_CLIENT_ID = "";
export const GOOGLE_IOS_CLIENT_ID = "";
