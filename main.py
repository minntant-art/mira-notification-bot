# -*- coding: utf-8 -*-
import logging
import os
import random
from datetime import datetime, time

import gspread
from oauth2client.service_account import ServiceAccountCredentials
from telegram import Update
from telegram.ext import (Application, CallbackContext, CommandHandler,
                          ConversationHandler, MessageHandler, filters)

# --- Settings ---
# လုံခြုံရေးအတွက် Token တွေကို Environment Variables မှာသိမ်းထားဖို့ အကြံပြုလိုပါတယ်။
# ဒီနေရာမှာ သင့်ရဲ့ Telegram Bot Token ကိုထည့်ပါ။
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "8246648431:AAFArtBeC40JRp7j2T9j1R-jLjpoSRyF3v8") 
# Google Sheet ရဲ့ နာမည်အတိအကျကို ဒီနေရာမှာထည့်ပါ။
GOOGLE_SHEET_NAME = os.getenv("GOOGLE_SHEET_NAME", "MiraNotificationDB")
# Google Service Account ကနေရလာတဲ့ credentials.json ဖိုင်ရဲ့ လမ်းကြောင်း
CREDENTIALS_FILE = "credentials.json"
TIMEZONE = "Asia/Yangon" # Not directly used by python datetime, but good practice

# --- Logging Setup ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Conversation States ---
DRINK_DETAILS = 1

# --- Message Pools (Full Lists) ---
benefitMessages = [
    "Staying alcohol-free helps your liver recover. 🍀 / အရက်မသောက်တာက အသည်းကို ပြန်ကောင်းစေတယ်။ 💪",
    "You’ll wake up fresher and more focused. 🌞 / နံနက်တိုင်း ပိုလန်းဆန်းပြီး အာရုံစူးစိုက်နိုင်တယ်။ 🌄",
    "You’ll save money and gain self-control. 💰 / ငွေချွေတာပြီး စိတ်ထိန်းနိုင်စွမ်း ပိုတိုးတယ်။ 🧘",
    "Skin looks brighter when you skip alcohol. ✨ / အသားအရေ ကြည်လင်တောက်ပလာတယ်။ 💫",
    "Better sleep = better mornings. 😴 / အိပ်ရေးဝခြင်းက လန်းဆန်းတဲ့မနက်ခင်းတွေကို ပိုင်ဆိုင်စေတယ်။ 🌅",
    "You make wiser decisions. 🎯 / ပိုပြီး bijakကျတဲ့ ဆုံးဖြတ်ချက်တွေ ချနိုင်တယ်။ 🧠",
    "Improved digestion and energy. ⚡ / အစာချေစနစ်နဲ့ ခွန်အားတွေ ပိုကောင်းလာတယ်။ 🍎",
    "Boosted immune system. 🩺 / ကိုယ်ခံအားစနစ် ပိုကောင်းလာတယ်။ 💪",
    "Clarity and motivation rise. 🧭 / စိတ်ကြည်လင်ပြီး တက်ကြွမှုတွေ တိုးပွားလာတယ်။ 🌈",
    "You inspire others by staying strong. 🌟 / ခိုင်မာစွာရပ်တည်ခြင်းဖြင့် တခြားသူတွေကို အားပေးနိုင်တယ်။ 🙌",
    "Healthy heart, calmer mind. ❤️ / ကျန်းမာတဲ့နှလုံးနဲ့ တည်ငြိမ်တဲ့စိတ်ကို ရရှိစေတယ်။ 🕊️",
    "Less anxiety, more confidence. 💬 / စိုးရိမ်စိတ်နည်းပြီး ယုံကြည်မှုပိုရှိလာတယ်။ 🌼",
    "You regain control of your time. ⏳ / ကိုယ့်အချိန်ကို ကိုယ်ပြန်ထိန်းချုပ်နိုင်လာတယ်။ 🕰️",
    "You get stronger mentally. 🧩 / စိတ်ဓာတ် ပိုပြီးကြံ့ခိုင်လာတယ်။ 💎",
    "Weight becomes easier to manage. ⚖️ / ကိုယ်အလေးချိန် ထိန်းသိမ်းရလွယ်ကူလာတယ်။ 🥗",
    "You’ll have more productive days. 💼 / ပိုပြီးအကျိုးရှိတဲ့ နေ့ရက်တွေကို ပိုင်ဆိုင်ရလိမ့်မယ်။ 💪",
    "You respect your body more. 🙏 / ကိုယ့်ခန္ဓာကိုယ်ကို ပိုပြီးလေးစားလာတယ်။ 💚",
    "Your memory improves. 🧠 / မှတ်ဉာဏ် ပိုကောင်းလာတယ်။ 🧩",
    "You feel peace inside. 🌿 / စိတ်ထဲမှာ ငြိမ်းချမ်းမှုကို ခံစားရတယ်။ ☁️",
    "You’ll live longer and healthier. 🕊️ / ပိုမိုကျန်းမာပြီး အသက်ရှည်ရှည်နေနိုင်ပါလိမ့်မယ်။ 🌞",
    "Self-esteem grows each day. 💫 / ကိုယ့်ကိုကိုယ်လေးစားစိတ် နေ့တိုင်းတိုးပွားလာတယ်။ 🪶",
    "Family feels proud of you. 👨‍👩‍👧 / မိသားစုက သင့်အတွက် ဂုဏ်ယူတယ်။ 💖",
    "You look younger and fresher. 🌸 / ပိုပြီးနုပျိုလန်းဆန်းတဲ့ ရုပ်ရည်ကို ပိုင်ဆိုင်လာတယ်။ ✨",
    "Alcohol-free days = Freedom. 🕊️ / အရက်မသောက်တဲ့နေ့တွေက လွတ်လပ်ခြင်းပါပဲ။ 💨",
    "Mind becomes calm and strong. 🧘 / စိတ်တည်ငြိမ်ပြီး အားကောင်းလာတယ်။ 💪",
    "You save time for things that matter. ⏰ / အရေးကြီးတဲ့အရာတွေအတွက် အချိန်ပိုရလာတယ်။ 💎",
    "You build discipline each day. 📆 / နေ့တိုင်း စည်းကမ်းကောင်းတွေ တည်ဆောက်နိုင်လာတယ်။ 🧩",
    "No regrets, only progress. 🚀 / နောင်တမရှိ၊ တိုးတက်မှုသာရှိတယ်။ 🌈",
    "Healthy routines replace bad habits. 🔁 / အကျင့်ဆိုးတွေနေရာမှာ ကျန်းမာတဲ့အလေ့အကျင့်တွေ အစားထိုးဝင်ရောက်လာတယ်။ 🌿",
    "Sleep deeper, dream better. 🌙 / နှစ်နှစ်ခြိုက်ခြိုက်အိပ်ပျော်ပြီး ပိုကောင်းတဲ့အိပ်မက်တွေမက်ပါစေ။ 😴",
    "Focus increases at work. 💼 / အလုပ်မှာ အာရုံစူးစိုက်မှု ပိုကောင်းလာတယ်။ 🎯",
    "Happiness feels natural. 🌞 / ပျော်ရွှင်မှုဆိုတာ သဘာဝအတိုင်းဖြစ်လာတယ်။ 💫",
    "Every sober day is a win. 🏆 / အရက်မသောက်တဲ့နေ့တိုင်းဟာ အောင်ပွဲတစ်ခုပါ။ 🥇",
    "You take back your power. ⚡ / ကိုယ့်စွမ်းအားကို ကိုယ်ပြန်ရယူနိုင်တယ်။ 💥",
    "Clear eyes, strong will. 👁️ / ကြည်လင်တဲ့မျက်လုံး၊ ခိုင်မာတဲ့စိတ်ဓာတ်။ 🌠",
    "Save your health, your time, your life. ⏳ / သင့်ကျန်းမာရေး၊ အချိန်နဲ့ ဘဝကို ကယ်တင်ပါ။ 💖",
    "You build a better future. 🏗️ / ပိုကောင်းတဲ့အနာဂတ်ကို တည်ဆောက်နေတာပါ။ 🛤️",
    "Alcohol-free means mind-free. 🌤️ / အရက်မသောက်ခြင်းက စိတ်လွတ်လပ်ခြင်းပါပဲ။ ☁️",
    "You glow differently now. 💎 / သင်ဟာ အရင်ကထက်ပိုပြီး တောက်ပနေပါပြီ။ 🌸",
    "You’re stronger than yesterday. 💪 / မနေ့ကထက် ဒီနေ့ ပိုแข็งแกร่งတယ်။ 🌞"
]

riskMessages = [
    "Drinking can hurt your liver. ⚠️ / အရက်က အသည်းကို ထိခိုက်စေတယ်။ 💔",
    "Poor sleep and headaches follow. 😴 / အိပ်ရေးပျက်ပြီး ခေါင်းကိုက်တတ်တယ်။ 😖",
    "You’ll feel weak tomorrow. 🕳️ / မနက်ဖြန်မှာ အားနည်းနေသလို ခံစားရလိမ့်မယ်။ 💤",
    "Money wasted for regret. 💸 / နောင်တအတွက် ငွေကုန်ကြေးကျများတယ်။ 😔",
    "It affects your focus. 🎯 / အာရုံစူးစိုက်မှုကို ထိခိုက်စေတယ်။ ⚠️",
    "Weight gain starts quietly. ⚖️ / ကိုယ်အလေးချိန် တိတ်တဆိတ်တက်လာနိုင်တယ်။ 🍺",
    "Emotional imbalance. 💢 / စိတ်ခံစားမှု မတည်ငြိမ်ဖြစ်စေတယ်။ 😩",
    "Anxiety the next day. 😣 / နောက်နေ့မှာ စိုးရိမ်စိတ်များစေတယ်။ 💭",
    "Bad sleep patterns. 🌙 / အိပ်စက်မှုပုံစံမမှန်ဖြစ်စေတယ်။ 😴",
    "You may lose control. 🌀 / ကိုယ့်ကိုယ်ကို မထိန်းချုပ်နိုင်ဖြစ်တတ်တယ်။ ⚡",
    "Alcohol damages cells. 🧬 / အရက်က ဆဲလ်တွေကို ပျက်စီးစေတယ်။ 💀",
    "Skin dullness. 💦 / အသားအရေ ညစ်နွမ်းစေတယ်။ 😞",
    "Relationships suffer. 💔 / ဆက်ဆံရေးတွေ ထိခိုက်တတ်တယ်။ 😢",
    "Confidence drops. 💬 / ကိုယ့်ကိုယ်ကိုယုံကြည်မှု ကျဆင်းစေတယ်။ 😔",
    "You might oversleep and lose time. ⏰ / အိပ်ချိန်လွန်ပြီး အချိန်တွေကုန်ဆုံးနိုင်တယ်။ 😴",
    "Harder to exercise. 🏃 / လေ့ကျင့်ခန်းလုပ်ဖို့ ခက်ခဲလာတယ်။ ⚠️",
    "Slower healing. 🩹 / ဒဏ်ရာအနာတရဖြစ်ရင် ကျက်ช้าတယ်။ 🕳️",
    "Low energy all day. ⚡ / တစ်နေ့လုံး အားအင်ကုန်ခမ်းနေတတ်တယ်။ 💨",
    "Depression risk rises. 🌧️ / စိတ်ကျရောဂါဖြစ်နိုင်ခြေ မြင့်တက်လာတယ်။ 🫤",
    "It can hurt your heart. ❤️ / နှလုံးကို ထိခိုက်နိုင်တယ်။ 💔",
    "Poor decision-making. 🧩 / ဆုံးဖြတ်ချက်မှားတွေ ချတတ်တယ်။ 😖",
    "Hangover ruins mornings. 🌅 / အရက်နာကျခြင်းက မနက်ခင်းတွေကို ဖျက်ဆီးတယ်။ ☁️",
    "Productivity drops. 📉 / ကုန်ထုတ်စွမ်းအား ကျဆင်းစေတယ်။ 😔",
    "You lose motivation. 🕳️ / စိတ်အားထက်သန်မှု ပျောက်ဆုံးစေတယ်။ 💭",
    "More regret tomorrow. ⏳ / မနက်ဖြန်မှာ ပိုပြီးနောင်တရစေတယ်။ 💧",
    "Increased fat storage. ⚖️ / အဆီပိုတွေ စုပုံလာစေတယ်။ 🍺",
    "Sleep quality decreases. 💤 / အိပ်စက်မှုအရည်အသွေး ကျဆင်းစေတယ်။ 😴",
    "Brain fog appears. 🧠 / ဦးနှောက် Nebelဖြစ်ပြီး ကြည်လင်မှုမရှိဖြစ်တတ်တယ်။ 🌫️",
    "Self-control fades. 💬 / ကိုယ့်ကိုယ်ကိုထိန်းချုပ်နိုင်စွမ်း လျော့နည်းလာတယ်။ ⚡",
    "Dehydration and fatigue. 💧 / ရေဓာတ်ခမ်းခြောက်ပြီး မောပန်းစေတယ်။ 😩",
    "Mood swings. 😡 / စိတ်ခံစားချက် အတက်အကျမြန်စေတယ်။ 💥",
    "Poor workout recovery. 🏋️ / လေ့ကျင့်ခန်းလုပ်ပြီးရင် နလန်ထဖို့ကြာတယ်။ 💢",
    "Alcohol harms your gut. 🍺 / အစာအိမ်နဲ့အူလမ်းကြောင်းကို ထိခိုက်စေတယ်။ ⚠️",
    "It steals tomorrow’s peace. 🌙 / မနက်ဖြန်ရဲ့ ငြိမ်းချမ်းမှုကို ခိုးယူသွားတယ်။ 💔",
    "Messes up your plans. 📆 / သင့်ရဲ့အစီအစဉ်တွေကို ပျက်စီးစေတယ်။ 🧭",
    "Sleep debt increases. ⏰ / အိပ်ရေးကြွေး တိုးပွားလာတယ်။ 😴",
    "It damages your discipline. 💥 / သင့်ရဲ့စည်းကမ်းကို ပျက်ပြားစေတယ်။ 😔",
    "You’ll crave more. 🔁 / ပိုပြီးတောင့်တလာစေတယ်။ ⚠️",
    "It’s never worth the regret. 💧 / နောင်တရတာနဲ့ ဘယ်တော့မှမတန်ဘူး။ 😢",
    "One drink delays progress. 🕰️ / တစ်ခွက်က တိုးတက်မှုကို နှောင့်နှေးစေတယ်။ 💭"
]

praiseMessages = [
    "👏 Well done today — you did your best! | 👏 ဒီနေ့ အကောင်းဆုံးကြိုးစားခဲ့တယ်။",
    "💪 You made progress. Be proud of yourself. | 💪 တိုးတက်မှုရှိခဲ့တယ်၊ ကိုယ့်ကိုယ်ကို ဂုဏ်ယူပါ။",
    "🎉 Another alcohol-free day achieved. Keep it up! | 🎉 အရက်မသောက်တဲ့ နောက်ထပ်နေ့တစ်နေ့ကို အောင်မြင်စွာဖြတ်ကျော်နိုင်ခဲ့ပြီ။",
    "😴 Rest well — tomorrow will be better. | 😴 ကောင်းကောင်းအနားယူပါ၊ မနက်ဖြန် ပိုကောင်းလာမှာပါ။",
    "🌟 Great job on your consistency today. | 🌟 ဒီနေ့ စקconsistentဖြစ်အောင် ကြိုးစားနိုင်ခဲ့တာ အရမ်းကောင်းတယ်။",
    "🔥 You stayed disciplined — amazing! | 🔥 စည်းကမ်းရှိရှိနေနိုင်ခဲ့တယ် — အံ့ဩဖို့ကောင်းတယ်။",
    "👍 Small wins matter — you did awesome. | 👍 သေးငယ်တဲ့အောင်မြင်မှုတွေက အရေးပါပါတယ်။ သင်အရမ်းတော်တယ်။",
    "💖 You respected yourself today. Good job. | 💖 ဒီနေ့ ကိုယ့်ကိုယ်ကိုလေးစားခဲ့တယ်။ ကောင်းပါတယ်။",
    "🛡️ Every day you resist is a win for the future. | 🛡️ သင် প্রতিহতလုပ်တဲ့နေ့တိုင်းဟာ အနာဂတ်အတွက် အောင်ပွဲတစ်ပွဲပါ။",
    "🏆 You are stronger than yesterday — keep shining. | 🏆 မနေ့ကထက် ဒီနေ့ သင်ပိုပြီးသန်မာလာတယ်။ ဆက်ပြီးတောက်ပနေပါ။",
    "🌙 The night thanks you for your effort. | 🌙 ဒီညက သင့်ရဲ့ကြိုးစားအားထုတ်မှုကို ကျေးဇူးတင်နေပါတယ်။",
    "🌳 Growth takes time — you are growing. | 🌳 ကြီးထွားဖို့ အချိန်ယူရပါတယ်။ သင်ဟာ ကြီးထွားနေတာပါ။",
    "💎 Your discipline is your greatest strength. | 💎 သင့်ရဲ့စည်းကမ်းက သင့်ရဲ့အကြီးမားဆုံးအားသာချက်ပါ။",
    "🎶 Today’s chapter closed nicely — tomorrow is fresh. | 🎶 ဒီနေ့အတွက်အခန်းက ကောင်းကောင်းပိတ်သိမ်းနိုင်ခဲ့ပြီ — မနက်ဖြန်က အသစ်စက်စက်ပါ။",
    "🍀 You did well — good habits are forming. | 🍀 သင်တော်ပါတယ် — အလေ့အကျင့်ကောင်းတွေ ဖြစ်တည်လာနေပါပြီ။",
    "💐 Be proud — today you chose health. | 💐 ဂုဏ်ယူပါ — ဒီနေ့ သင်ကျန်းမာရေးကို ရွေးချယ်ခဲ့တယ်။",
    "🧘 Calmness you earned today will reward you. | 🧘 ဒီနေ့ သင်ရရှိခဲ့တဲ့ တည်ငြိမ်မှုက သင့်ကိုဆုချပါလိမ့်မယ်။",
    "💥 Discipline beats temptation again — nice work. | 💥 စည်းကမ်းက သွေးဆောင်မှုကို နောက်တစ်ကြိမ်အနိုင်ယူလိုက်ပြန်ပြီ — ကောင်းတယ်။",
    "🌞 Another step toward freedom. | 🌞 လွတ်လပ်မှုဆီသို့ နောက်ထပ်ခြေတစ်လှမ်း။",
    "📈 Progress is visible — keep walking forward. | 📈 တိုးတက်မှုကို မြင်နေရပြီ — ရှေ့ဆက်လျှောက်ပါ။",
    "🎯 You hit today’s goal — amazing! | 🎯 ဒီနေ့ရဲ့ပန်းတိုင်ကို သင်ရောက်ရှိခဲ့ပြီ — အံ့ဩစရာပဲ။",
    "🧡 You are caring for your future self. | 🧡 သင်ဟာ သင့်အနာဂတ်ကိုယ်သင် ဂရုစိုက်နေတာပါ။",
    "🌌 Rest knowing you’re on the right path. | 🌌 သင်လမ်းမှန်ပေါ်ရောက်နေတာကို သိပြီး အနားယူပါ။",
    "🌟 Proud moment — you resisted well today. | 🌟 ဂုဏ်ယူစရာအခိုက်အတန့် — ဒီနေ့ သင်ကောင်းကောင်း প্রতিহতနိုင်ခဲ့တယ်။",
    "💪 You gained inner strength today. | 💪 ဒီနေ့ သင်အတွင်းစိတ်ခွန်အားတွေ ရရှိခဲ့တယ်။",
    "🏅 You are achieving something meaningful. | 🏅 သင်ဟာ အဓိပ္ပာယ်ရှိတဲ့အရာတစ်ခုကို အောင်မြင်နေတာပါ။",
    "🌙 Sleep peacefully knowing you did well. | 🌙 သင်ကောင်းကောင်းလုပ်နိုင်ခဲ့တာကိုသိပြီး ငြိမ်းချမ်းစွာအိပ်စက်ပါ။",
    "🎊 Celebrate the win — tomorrow we grow again. | 🎊 အောင်ပွဲကို ဂုဏ်ပြုပါ — မနက်ဖြန်မှာ ကျွန်တော်တို့ထပ်ပြီး ကြီးထွားကြမယ်။",
    "💡 Your effort lights your future. | 💡 သင့်ရဲ့ကြိုးစားမှုက သင့်အနာဂတ်ကို လင်းလက်စေတယ်။",
    "🌿 One day at a time — you did today. | 🌿 တစ်နေ့ချင်းစီပါပဲ — ဒီနေ့ကို သင်အောင်မြင်ခဲ့ပြီ။",
    "🔑 You chose control, not craving. | 🔑 သင်ဟာ တောင့်တမှုကိုမဟုတ်ဘဲ ထိန်းချုပ်မှုကို ရွေးချယ်ခဲ့တယ်။",
    "⚡ Your willpower grew stronger tonight. | ⚡ ဒီညမှာ သင့်စိတ်ဓာတ်ခွန်အားတွေ ပိုပြီးသန်မာလာတယ်။",
    "🌹 Beautiful self-respect shown today. | 🌹 ဒီနေ့မှာ လှပတဲ့ကိုယ့်ကိုယ်ကိုလေးစားမှုကို ပြသနိုင်ခဲ့တယ်။",
    "✨ You are rewriting your story daily. | ✨ သင်ဟာ သင့်ရဲ့ဇာတ်လမ်းကို နေ့တိုင်းပြန်လည်ရေးသားနေတာပါ။",
    "💫 Keep shining — progress never stops. | 💫 ဆက်ပြီးတောက်ပနေပါ — တိုးတက်မှုက ဘယ်တော့မှမရပ်တန့်ပါဘူး။",
    "🧭 You stayed on track today. | 🧭 ဒီနေ့ သင်လမ်းကြောင်းမှန်ပေါ်မှာ နေနိုင်ခဲ့တယ်။",
    "🔥 Your self-control is inspiring. | 🔥 သင့်ရဲ့စိတ်ထိန်းနိုင်စွမ်းက အားကျစရာကောင်းပါတယ်။",
    "🌈 A positive step — tomorrow is brighter. | 🌈 အကောင်းမြင်တဲ့ခြေတစ်လှမ်း — မနက်ဖြန်က ပိုပြီးတောက်ပလာမှာပါ။",
    "🏵️ You honored your promise to yourself. | 🏵️ သင်ကိုယ့်ကိုယ်ကိုပေးထားတဲ့ကတိကို သင်လေးစားခဲ့တယ်။",
    "🎇 Another alcohol-free night is victory. | 🎇 အရက်မသောက်တဲ့နောက်ထပ်ညတစ်ညက အောင်ပွဲတစ်ခုပါပဲ။"
]

restartMessages = [
    "🌱 Restart! Every end is a new beginning. | 🌱 ပြန်စပါ။ အဆုံးတိုင်းဟာ အစအသစ်တစ်ခုပါပဲ။",
    "💪 You’ve got this! | 💪 သင်လုပ်နိုင်ပါတယ်။",
    "🌄 New day, new strength, new chance. | 🌄 နေ့သစ်၊ ခွန်အားအသစ်၊ အခွင့်အရေးအသစ်။",
    "🔥 Fall down seven times, stand up eight. | 🔥 ခုနစ်ကြိမ်လဲ၊ ရှစ်ကြိမ်ထ။",
    "🌟 Progress isn’t lost — restart continues the path. | 🌟 တိုးတက်မှုက ပျောက်ဆုံးမသွားပါဘူး — ပြန်စခြင်းက လမ်းကြောင်းကိုဆက်သွားနေတာပါ။",
    "🚀 Restart = proof you refuse to quit. | 🚀 ပြန်စခြင်း = သင်အရှုံးမပေးဘူးဆိုတဲ့ သက်သေပါပဲ။",
    "🧭 Keep moving forward, restarts count too. | 🧭 ရှေ့ဆက်သွားပါ၊ ပြန်စတာတွေကလည်း အရေးပါတယ်။",
    "💡 Mistakes are proof you’re trying. | 💡 အမှားတွေက သင်ကြိုးစားနေတယ်ဆိုတဲ့ သက်သေပါပဲ။",
    "🌈 Every restart is a fresh opportunity. | 🌈 ပြန်စခြင်းတိုင်းဟာ အခွင့်အရေးအသစ်တစ်ခုပါ။",
    "💖 Forgive yourself, move forward stronger. | 💖 ကိုယ့်ကိုယ်ကိုခွင့်လွှတ်ပြီး ပိုသန်မာစွာရှေ့ဆက်ပါ။",
    "🌊 The tide goes out but always returns. | 🌊 ဒီရေကျသွားပေမယ့် အမြဲပြန်တက်လာမှာပါ။",
    "🌞 Restart means you haven’t given up. | 🌞 ပြန်စတယ်ဆိုတာ သင်အရှုံးမပေးသေးဘူးဆိုတဲ့ အဓိပ္ပာယ်ပါ။",
    "🍀 Growth comes from every restart. | 🍀 ကြီးထွားမှုတိုင်းဟာ ပြန်စခြင်းတိုင်းကနေ လာပါတယ်။",
    "🎯 Reset, refocus, restart. | 🎯 ပြန်လည်သတ်မှတ်၊ ပြန်လည်အာရုံစိုက်၊ ပြန်လည်စတင်။",
    "🏔️ Every mountain climb needs pauses. | 🏔️ တောင်တက်ခရီးတိုင်းမှာ ရပ်နားချိန်တွေ လိုအပ်ပါတယ်။",
    "🛠️ Restarts are building blocks, not failures. | 🛠️ ပြန်စခြင်းတွေက တည်ဆောက်မှုအစိတ်အပိုင်းတွေပါ၊ ရှုံးနိမ့်မှုတွေမဟုတ်ပါဘူး။",
    "🌼 Each day is a blank page — rewrite it. | 🌼 နေ့တိုင်းဟာ စာမျက်နှာအလွတ်တစ်ခုပါပဲ — ပြန်လည်ရေးသားလိုက်ပါ။",
    "🔥 Restart with stronger determination. | 🔥 ပိုခိုင်မာတဲ့ဆုံးဖြတ်ချက်နဲ့ ပြန်စပါ။",
    "🌍 Success = many restarts, no giving up. | 🌍 အောင်မြင်မှု = အကြိမ်များစွာပြန်စခြင်း၊ အရှုံးမပေးခြင်း။",
    "✨ Restart is a brave decision. | ✨ ပြန်စတင်ခြင်းဟာ ရဲရင့်တဲ့ဆုံးဖြတ်ချက်တစ်ခုပါ။"
]

# --- Google Sheets Functions ---
def setup_google_sheet():
    """Google Sheets API နဲ့ ချိတ်ဆက်ပြီး သတ်မှတ်ထားတဲ့ Sheet ကို ရယူပါမယ်။"""
    try:
        scope = ["https://spreadsheets.google.com/feeds", 'https://www.googleapis.com/auth/spreadsheets',
                 "https://www.googleapis.com/auth/drive.file", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, scope)
        client = gspread.authorize(creds)
        sheet = client.open(GOOGLE_SHEET_NAME).sheet1
        
        # Header ရှိမရှိစစ်ဆေးပြီး မရှိရင်ထည့်မယ်
        if not sheet.row_values(1):
            sheet.insert_row(["Chat_ID", "Username", "Last_Sober_Date", "Last_Update_Time"])
        return sheet
    except FileNotFoundError:
        logger.error(f"Error: '{CREDENTIALS_FILE}' not found. Please follow instructions.md to set it up.")
        return None
    except Exception as e:
        logger.error(f"An error occurred with Google Sheets: {e}")
        return None

# --- Helper Functions ---
def get_user_row(sheet, chat_id):
    """User ရဲ့ chat_id ကိုသုံးပြီး Sheet ထဲက သူတို့ရဲ့ data row ကိုရှာမယ်။ မရှိသေးရင် row အသစ်ဖန်တီးပေးမယ်။"""
    try:
        cell = sheet.find(str(chat_id))
        return cell.row
    except gspread.exceptions.CellNotFound:
        # User အသစ်ဆိုရင် row အသစ်ထည့်မယ်။ Last_Sober_Date ကို လက်ရှိနေ့စွဲ သတ်မှတ်
        new_row = [str(chat_id), "", datetime.now().strftime("%Y-%m-%d"), datetime.now().isoformat()]
        sheet.append_row(new_row)
        return len(sheet.get_all_values())

def update_user_username(sheet, row, username):
    """User ရဲ့ username ကို update လုပ်မယ်။"""
    sheet.update_cell(row, 2, username or "")

def calculate_alcohol_free_days(sheet, row_num):
    """နောက်ဆုံးအရက်သောက်သုံးခဲ့တဲ့နေ့ကနေ ရက်အရေအတွက်ကို တွက်ချက်ပေးမယ်။"""
    try:
        last_sober_date_str = sheet.cell(row_num, 3).value
        # Date format က 'YYYY-MM-DD' ဖြစ်ရမယ်
        last_sober_date = datetime.strptime(last_sober_date_str, "%Y-%m-%d").date()
        today = datetime.now().date()
        delta = today - last_sober_date
        return delta.days
    except (ValueError, TypeError):
        logger.warning(f"Could not parse date for row {row_num}. Defaulting to 0 days.")
        return 0

def get_random_message(message_list):
    """ပေးထားတဲ့ list ထဲက message တစ်ခုကို ကျပန်းရွေးပေးမယ်။"""
    return random.choice(message_list)
    
# --- Telegram Command Handlers ---
async def start(update: Update, context: CallbackContext) -> None:
    """Bot ကိုစသုံးတဲ့အခါ ပထမဆုံးပြသပေးမယ့် message။"""
    user = update.effective_user
    chat_id = user.id
    
    sheet = setup_google_sheet()
    if not sheet:
        await update.message.reply_text("Bot မှာ ပြင်ဆင်မှုအချို့လိုအပ်နေပါတယ်။ ခဏနေမှ ပြန်ကြိုးစားပါ။")
        return

    row_num = get_user_row(sheet, chat_id)
    update_user_username(sheet, row_num, user.username)

    # ရှိပြီးသား jobs တွေကိုဖယ်ရှားပြီး အသစ်ထပ်ထည့်မယ်
    morning_job_name = f'morning_reminder_{chat_id}'
    night_job_name = f'night_reminder_{chat_id}'
    current_jobs = context.job_queue.get_jobs_by_name(morning_job_name)
    for job in current_jobs:
        job.schedule_removal()
    current_jobs = context.job_queue.get_jobs_by_name(night_job_name)
    for job in current_jobs:
        job.schedule_removal()
    
    context.job_queue.run_daily(morning_reminder, time=time(hour=8, minute=0), chat_id=chat_id, name=morning_job_name)
    context.job_queue.run_daily(night_reminder, time=time(hour=21, minute=0), chat_id=chat_id, name=night_job_name)

    await update.message.reply_html(
        f"👋 မင်္ဂလာပါ {user.mention_html()}!\n\n"
        "MiraNotification bot မှ ကြိုဆိုပါတယ်။ ဒီ bot က သင့်ရဲ့ အရက်ဖြတ်ခြင်းခရီးကို အထောက်အကူပြုပေးမှာပါ။\n\n"
        "⏰ <b>အလိုအလျောက် သတိပေးချက်များ:</b>\n"
        "- မနက် ၈ နာရီ: ခွန်အားဖြည့်စာ၊ ဆေးသောက်ရန် သတိပေးချက်များ။\n"
        "- ည ၉ နာရီ: ညပိုင်း သတိပေးချက်များ။\n\n"
        "✍️ <b>မှတ်တမ်းတင်ရန်:</b>\n"
        "အရက်သောက်မိပါက သောက်သုံးသည့် အမျိုးအစားနှင့် ပမာဏကို မှတ်တမ်းတင်ရန် /drank command ကို အသုံးပြုပါ။",
    )

async def morning_reminder(context: CallbackContext) -> None:
    """မနက် ၈ နာရီမှာ ပုံမှန်ပို့ပေးမယ့် message။"""
    chat_id = context.job.chat_id
    sheet = setup_google_sheet()
    if not sheet:
        logger.warning(f"Could not send morning reminder to {chat_id}: Google Sheet not available.")
        return

    row_num = get_user_row(sheet, chat_id)
    alcohol_free_days = calculate_alcohol_free_days(sheet, row_num)
    sheet.update_cell(row_num, 4, datetime.now().isoformat()) # update time ကိုပြင်မယ်
    
    benefit = get_random_message(benefitMessages)
    risk = get_random_message(riskMessages)
    date_str = datetime.now().strftime('%Y-%m-%d')
    
    message = (
        f"🌅 *Good Morning!* \n\n"
        f"📅 Date: {date_str}\n\n"
        f"🧠 *Motivation of the Day*\n"
        f"✅ If you stay alcohol-free: {benefit}\n\n"
        f"❌ If you drink: {risk}\n\n"
        f"🍀 *Alcohol-Free Days:* {alcohol_free_days} day" + ("s" if alcohol_free_days != 1 else "") + " ✅\n\n"
        f"💊 *Morning Medicine Reminder:*\n- Amlodipine\n- Vitamin B1\n- Livolin Forte\n\n"
        f"📌 သွေးပေါင်ချိန်ဖို့ မမေ့နဲ့ဦးနော် 💚"
    )
    
    await context.bot.send_message(chat_id=chat_id, text=message, parse_mode='Markdown')

async def night_reminder(context: CallbackContext) -> None:
    """ည ၉ နာရီမှာ ပုံမှန်ပို့ပေးမယ့် message။"""
    chat_id = context.job.chat_id
    sheet = setup_google_sheet()
    if not sheet:
        logger.warning(f"Could not send night reminder to {chat_id}: Google Sheet not available.")
        return
        
    row_num = get_user_row(sheet, chat_id)
    alcohol_free_days = calculate_alcohol_free_days(sheet, row_num)
    praise = get_random_message(praiseMessages)
    
    message = (
        f"🌙 *Good Night!* \n\n"
        f"🍀 *Alcohol-Free Days:* {alcohol_free_days} ✅\n\n"
        f"💬 {praise}\n\n"
        f"💊 *Night Medicine Reminder:*\n- Diazepam\n- Losartan\n\n"
        f"😴 အေးအေးချမ်းချမ်း အိပ်စက်နိုင်ပါစေ 💚"
    )
    
    await context.bot.send_message(chat_id=chat_id, text=message, parse_mode='Markdown')
    
async def drank_command(update: Update, context: CallbackContext) -> int:
    """အရက်သောက်ခြင်းကို မှတ်တမ်းတင်ရန် စတင်မယ့် command။"""
    await update.message.reply_text(
        "စိတ်မကောင်းပါဘူး။ သင်သောက်သုံးခဲ့တဲ့ အရက်အမျိုးအစားနဲ့ ပမာဏကို ရေးပြီးပို့ပေးပါ။\n\n"
        "ဥပမာ: Beer 2 cans"
    )
    return DRINK_DETAILS

async def log_drink_and_reset(update: Update, context: CallbackContext) -> int:
    """သောက်သုံးခဲ့တဲ့ အရက်အကြောင်းကို log လုပ်ပြီး counter ကို reset လုပ်မယ်။"""
    chat_id = update.effective_user.id
    drink_info = update.message.text
    
    sheet = setup_google_sheet()
    if not sheet:
        await update.message.reply_text("Bot မှာ ပြင်ဆင်မှုအချို့လိုအပ်နေပါတယ်။ ခဏနေမှ ပြန်ကြိုးစားပါ။")
        return ConversationHandler.END

    # ဒုတိယ sheet (Log) ကိုရယူမယ်
    try:
        log_sheet = sheet.client.worksheet("Log")
    except gspread.exceptions.WorksheetNotFound:
        log_sheet = sheet.client.add_worksheet(title="Log", rows="100", cols="20")
        log_sheet.insert_row(["Timestamp", "Chat_ID", "Username", "Drink_Info"])

    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_row = [timestamp, str(chat_id), update.effective_user.username, drink_info]
    log_sheet.append_row(log_row)

    # ပထမ sheet မှာ Last_Sober_Date ကို လက်ရှိနေ့စွဲအဖြစ် update လုပ်မယ်
    user_row = get_user_row(sheet, chat_id)
    sheet.update_cell(user_row, 3, datetime.now().strftime("%Y-%m-%d")) 
    sheet.update_cell(user_row, 4, datetime.now().isoformat())
    
    restart_message = get_random_message(restartMessages)
    
    await update.message.reply_text(
        "မှတ်တမ်းတင်ပြီးပါပြီ။ အရက်မသောက်ဘဲနေနိုင်ခဲ့သောရက်ကို (0) သို့ ပြန်လည်သတ်မှတ်လိုက်ပါတယ်။\n\n"
        f"{restart_message}"
    )
    return ConversationHandler.END

async def cancel(update: Update, context: CallbackContext) -> int:
    """Conversation ကို ပယ်ဖျက်မယ်။"""
    await update.message.reply_text('လုပ်ဆောင်မှုကို ပယ်ဖျက်လိုက်ပါတယ်။')
    return ConversationHandler.END

def main() -> None:
    """Bot ကို စတင်လည်ပတ်စေမယ်။"""
    if TELEGRAM_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        logger.error("Telegram Token ကို main.py ထဲမှာ (သို့) Environment Variable အဖြစ် ထည့်သွင်းပါ။")
        return

    application = Application.builder().token(TELEGRAM_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('drank', drank_command)],
        states={
            DRINK_DETAILS: [MessageHandler(filters.TEXT & ~filters.COMMAND, log_drink_and_reset)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(conv_handler)
    
    logger.info("Bot is starting...")
    application.run_polling()

if __name__ == '__main__':
    main()
