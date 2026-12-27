// วันที่ตามเวลาในเครื่อง (toISOString เป็น UTC ทำให้วันเพี้ยนก่อน 07:00 ในไทย)
const pad = (n) => String(n).padStart(2, "0");
export const localMonth = (d = new Date()) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
export const localDate = (d = new Date()) => `${localMonth(d)}-${pad(d.getDate())}`;
