"""
FitVision AI - Main Streamlit Application

Run with: streamlit run run.py
(run.py at project root simply imports and runs this)

Routing is done via st.session_state["page"] rather than Streamlit's
file-based multipage system, so all pages share one process/session
cleanly and the live-camera loop can control its own rerun cycle.
"""
import time
import cv2
import streamlit as st
import plotly.express as px
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.database.db import create_all_tables, get_session
from app.workouts.exercise_library import seed_exercises
from app.auth.auth_service import register_user, login_user, AuthError
from app.services.profile_service import create_or_update_profile, get_profile, VALID_GOALS, VALID_LEVELS
from app.services.plan_service import generate_plan, get_active_plan, get_plan_exercises, explain_progression
from app.services.session_service import (
    start_session_record, save_exercise_result, complete_session, get_history,
)
from app.gamification.gamification_service import get_gamification_summary, get_achievements
from app.analytics.analytics_service import get_dashboard_summary, get_weekly_activity, get_reps_over_time, get_duration_trend
from app.models.models import Exercise

from app.cv.pose_estimator import PoseEstimator
from app.cv.feature_extractor import extract_features
from app.cv.rep_counter import get_counter
from app.cv.feedback_engine import get_feedback
from app.cv.voice_coach import VoiceCoach
from app.ml.classifier import predict_form_quality

from app.ui.theme import inject_theme
from app.ui.components import stat_card, badge, safety_disclaimer, feedback_banner

EXERCISE_KEY_MAP = {"Squat": "squat", "Bicep Curl": "bicep_curl", "Push-up": "pushup"}

st.set_page_config(page_title="FitVision AI", page_icon="💪", layout="wide")
inject_theme(st)

# ---------------------------------------------------------------------------
# Bootstrap: ensure DB exists and exercises are seeded (idempotent)
# ---------------------------------------------------------------------------
create_all_tables()
_seed_session = get_session()
seed_exercises(_seed_session)
_seed_session.close()

# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------
defaults = {
    "page": "landing",
    "user_id": None,
    "username": None,
    "live_exercise": None,
    "live_running": False,
    "voice_enabled": True,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def go(page):
    st.session_state["page"] = page


def logged_in():
    return st.session_state["user_id"] is not None


# ---------------------------------------------------------------------------
# Sidebar navigation (only shown once logged in)
# ---------------------------------------------------------------------------
def sidebar_nav():
    with st.sidebar:
        st.markdown("### 💪 FitVision AI")
        st.caption(f"Logged in as **{st.session_state['username']}**")
        if st.button("🏠 Dashboard", use_container_width=True):
            go("dashboard")
        if st.button("🏋️ Workout Plan", use_container_width=True):
            go("workout_plan")
        if st.button("📚 Exercise Library", use_container_width=True):
            go("exercise_library")
        if st.button("📈 Progress", use_container_width=True):
            go("progress")
        if st.button("🗓️ History", use_container_width=True):
            go("history")
        if st.button("👤 Profile", use_container_width=True):
            go("profile")
        if st.button("⚙️ Settings", use_container_width=True):
            go("settings")
        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            for k in defaults:
                st.session_state[k] = defaults[k]
            st.rerun()


# ---------------------------------------------------------------------------
# PAGE: Landing
# ---------------------------------------------------------------------------
def page_landing():
    st.markdown('<p class="fv-hero-title">FITVISION AI</p>', unsafe_allow_html=True)
    st.markdown('<p class="fv-hero-tagline">Train Smarter. Move Better. Stay Consistent.</p>', unsafe_allow_html=True)
    st.write("")
    st.write("Your intelligent personal fitness trainer, powered by real-time computer vision and machine learning.")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="fv-card">📷<br><b>Real-time pose detection</b><br>MediaPipe tracks your body live.</div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="fv-card">🔢<br><b>Automatic rep counting</b><br>No manual counting needed.</div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="fv-card">🏆<br><b>Gamified progress</b><br>XP, streaks, badges, levels.</div>', unsafe_allow_html=True)

    st.write("")
    c1, c2 = st.columns(2)
    if c1.button("Login", use_container_width=True):
        go("login")
    if c2.button("Create Account", use_container_width=True):
        go("register")

    safety_disclaimer(st)


# ---------------------------------------------------------------------------
# PAGE: Login / Register
# ---------------------------------------------------------------------------
def page_login():
    st.subheader("Login to FitVision AI")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
    if submitted:
        try:
            user = login_user(username, password)
            st.session_state["user_id"] = user.id
            st.session_state["username"] = user.username
            profile = get_profile(user.id)
            go("dashboard" if profile else "onboarding")
            st.rerun()
        except AuthError as e:
            st.error(str(e))
    if st.button("Don't have an account? Register"):
        go("register")


def page_register():
    st.subheader("Create your FitVision AI account")
    with st.form("register_form"):
        username = st.text_input("Username")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Register")
    if submitted:
        try:
            user = register_user(username, email, password)
            st.success("Account created! Please log in.")
            go("login")
            st.rerun()
        except AuthError as e:
            st.error(str(e))
    if st.button("Already have an account? Login"):
        go("login")


# ---------------------------------------------------------------------------
# PAGE: Onboarding
# ---------------------------------------------------------------------------
def page_onboarding():
    st.subheader("Let's personalize your training")
    with st.form("onboarding_form"):
        age = st.number_input("Age", min_value=13, max_value=90, value=22)
        goal = st.selectbox("Fitness Goal", VALID_GOALS, format_func=lambda g: g.replace("_", " ").title())
        level = st.selectbox("Experience Level", VALID_LEVELS, format_func=str.title)
        duration = st.slider("Preferred workout duration (minutes)", 5, 60, 15)
        frequency = st.slider("Workouts per week", 1, 7, 3)
        submitted = st.form_submit_button("Generate My Plan")
    if submitted:
        create_or_update_profile(st.session_state["user_id"], age, goal, level, duration, frequency)
        generate_plan(st.session_state["user_id"], level)
        st.success("Your personalized plan is ready!")
        go("dashboard")
        st.rerun()


# ---------------------------------------------------------------------------
# PAGE: Dashboard
# ---------------------------------------------------------------------------
def page_dashboard():
    user_id = st.session_state["user_id"]
    st.subheader(f"Welcome back, {st.session_state['username']}! 👋")

    dash = get_dashboard_summary(user_id)
    gam = get_gamification_summary(user_id)

    c1, c2, c3, c4 = st.columns(4)
    stat_card(st, "Total Workouts", dash["total_workouts"], c1)
    stat_card(st, "Total Reps", dash["total_reps"], c2)
    stat_card(st, "🔥 Current Streak", f"{gam['current_streak']} days", c3)
    stat_card(st, "Level", f"{gam['level']} - {gam['level_name']}", c4)

    c5, c6 = st.columns(2)
    stat_card(st, "XP", gam["xp"], c5)
    stat_card(st, "Coins", gam["coins"], c6)

    st.write("")
    if st.button("▶️ Start Today's Workout", type="primary", use_container_width=True):
        go("workout_plan")
        st.rerun()

    achievements = get_achievements(user_id)
    if achievements:
        st.write("**Achievements**")
        for a in achievements[:6]:
            badge(st, f"🏆 {a.badge_name}")

    safety_disclaimer(st)


# ---------------------------------------------------------------------------
# PAGE: Workout Plan
# ---------------------------------------------------------------------------
def page_workout_plan():
    user_id = st.session_state["user_id"]
    st.subheader("Today's Workout Plan")

    plan = get_active_plan(user_id)
    if not plan:
        profile = get_profile(user_id)
        level = profile.experience_level if profile else "beginner"
        plan = generate_plan(user_id, level)

    st.info(explain_progression(user_id))

    plan_exercises = get_plan_exercises(plan.id)
    for pe in plan_exercises:
        with st.container():
            st.markdown(
                f'<div class="fv-card"><b>{pe.exercise.name}</b> — {pe.target_reps} reps<br>'
                f'<span style="color:#9ca3af;">{pe.exercise.instructions}</span></div>',
                unsafe_allow_html=True,
            )
            if st.button(f"Start {pe.exercise.name}", key=f"start_{pe.exercise.id}"):
                st.session_state["live_exercise"] = pe.exercise.name
                st.session_state["live_target_reps"] = pe.target_reps
                st.session_state["live_exercise_id"] = pe.exercise.id
                go("live_trainer")
                st.rerun()

    safety_disclaimer(st)


# ---------------------------------------------------------------------------
# PAGE: Exercise Library
# ---------------------------------------------------------------------------
def page_exercise_library():
    st.subheader("Exercise Library")
    session = get_session()
    exercises = session.query(Exercise).all()
    session.close()

    for ex in exercises:
        with st.expander(f"{ex.name} ({ex.difficulty})"):
            st.write(f"**Instructions:** {ex.instructions}")
            st.write(f"**Target movement:** {ex.target_movement}")
            st.write(f"**Common mistakes:** {ex.common_mistakes}")
            st.write(f"**Recommended reps:** {ex.recommended_reps} | **Rest:** {ex.rest_seconds}s")
            st.warning(f"⚠️ {ex.safety_notes}")


# ---------------------------------------------------------------------------
# PAGE: Live AI Trainer
# ---------------------------------------------------------------------------
def page_live_trainer():
    exercise_name = st.session_state.get("live_exercise")
    if not exercise_name:
        st.warning("No exercise selected.")
        if st.button("Back to Workout Plan"):
            go("workout_plan")
            st.rerun()
        return

    exercise_key = EXERCISE_KEY_MAP[exercise_name]
    target_reps = st.session_state.get("live_target_reps", 10)

    st.subheader(f"Live AI Trainer — {exercise_name}")
    gam = get_gamification_summary(st.session_state["user_id"])
    st.caption(f"🔥 {gam['current_streak']} day streak")

    frame_placeholder = st.empty()
    hud_col1, hud_col2, hud_col3 = st.columns(3)
    rep_placeholder = hud_col1.empty()
    form_placeholder = hud_col2.empty()
    phase_placeholder = hud_col3.empty()
    coach_placeholder = st.empty()

    start_col, stop_col = st.columns(2)
    start_clicked = start_col.button("▶️ Start Camera", type="primary")
    stop_clicked = stop_col.button("⏹️ End Workout")

    if start_clicked:
        st.session_state["live_running"] = True
    if stop_clicked:
        st.session_state["live_running"] = False

    if st.session_state["live_running"]:
        _run_live_loop(exercise_key, exercise_name, target_reps,
                        frame_placeholder, rep_placeholder, form_placeholder,
                        phase_placeholder, coach_placeholder)
    else:
        st.info("Click **Start Camera** to begin. Your webcam feed and pose skeleton will appear here.")

    safety_disclaimer(st)


def _run_live_loop(exercise_key, exercise_name, target_reps, frame_ph, rep_ph, form_ph, phase_ph, coach_ph):
    """
    Real webcam capture + MediaPipe pose loop. NOTE: this requires an actual
    webcam on the machine running `streamlit run` - it will not produce video
    in a headless/server-only environment.
    """
    user_id = st.session_state["user_id"]
    exercise_id = st.session_state["live_exercise_id"]

    session_db_id = start_session_record(user_id, workout_plan_id=None)

    pose_estimator = PoseEstimator()
    counter = get_counter(exercise_key)
    voice = VoiceCoach(enabled=st.session_state.get("voice_enabled", True))

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.error("Could not access webcam. Make sure a camera is connected and permitted.")
        st.session_state["live_running"] = False
        return

    voice.speak("Ready? Start.", force=True)
    start_time = time.time()

    try:
        while st.session_state["live_running"] and counter.reps < target_reps:
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)
            annotated, landmarks = pose_estimator.process(frame)

            if landmarks:
                features = extract_features(exercise_key, landmarks)
                rep_result = counter.update(features)

                ml_label = None
                if rep_result.get("ml_features"):
                    ml_label = predict_form_quality(rep_result["ml_features"])

                fb = get_feedback(rep_result, ml_label)

                if rep_result["rep_completed"]:
                    voice.speak("Good rep." if fb["color"] == "green" else "Adjust your form.")
                elif rep_result.get("flags"):
                    voice.speak(rep_result["flags"][0])

                rep_ph.markdown(f'<div class="fv-rep-counter">{counter.reps} / {target_reps}</div>', unsafe_allow_html=True)
                feedback_banner(form_ph, fb["message"], fb["color"])
                phase_ph.markdown(f"**Phase:** {rep_result['phase'].capitalize()}")
                coach_ph.markdown(f"🗣️ *\"{fb['message']}\"*")
            else:
                coach_ph.markdown("🗣️ *No person detected - step into frame.*")

            frame_placeholder_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            frame_ph.image(frame_placeholder_rgb, channels="RGB", use_container_width=True)

            time.sleep(0.03)  # ~30fps cap to keep Streamlit responsive
    finally:
        cap.release()
        pose_estimator.close()
        voice.close()

    duration = int(time.time() - start_time)
    save_exercise_result(
        session_db_id, exercise_id,
        reps_completed=counter.reps, reps_target=target_reps,
        good_form_reps=counter.good_form_reps,
    )
    summary = complete_session(session_db_id, duration_seconds=duration, user_id=user_id)

    st.session_state["live_running"] = False
    st.session_state["last_summary"] = summary
    st.session_state["last_exercise_name"] = exercise_name
    go("workout_summary")
    st.rerun()


# ---------------------------------------------------------------------------
# PAGE: Workout Summary
# ---------------------------------------------------------------------------
def page_workout_summary():
    summary = st.session_state.get("last_summary")
    if not summary:
        st.info("No recent workout to show.")
        if st.button("Back to Dashboard"):
            go("dashboard")
            st.rerun()
        return

    st.markdown("## 🎉 WORKOUT COMPLETE")
    st.write(f"**{st.session_state.get('last_exercise_name', 'Exercise')}**: "
             f"{summary['good_form_reps']} good-form reps out of {summary['total_reps']} total")

    c1, c2, c3 = st.columns(3)
    stat_card(st, "XP Earned", f"+{summary['xp_gained']}", c1)
    stat_card(st, "Coins Earned", f"+{summary['coins_gained']}", c2)
    stat_card(st, "🔥 Streak", f"{summary['current_streak']} days", c3)

    if summary.get("leveled_up"):
        st.success(f"🎉 Level up! You're now Level {summary['level']} - {summary['level_name']}")

    for badge_name in summary.get("new_badges", []):
        st.success(f"🏆 Achievement Unlocked: {badge_name}")

    c4, c5 = st.columns(2)
    if c4.button("View Progress", use_container_width=True):
        go("progress")
        st.rerun()
    if c5.button("Next Workout", use_container_width=True):
        go("workout_plan")
        st.rerun()


# ---------------------------------------------------------------------------
# PAGE: Progress / Analytics
# ---------------------------------------------------------------------------
def page_progress():
    user_id = st.session_state["user_id"]
    st.subheader("Progress Analytics")

    dash = get_dashboard_summary(user_id)
    c1, c2, c3, c4 = st.columns(4)
    stat_card(st, "Total Workouts", dash["total_workouts"], c1)
    stat_card(st, "Total Reps", dash["total_reps"], c2)
    stat_card(st, "Completion Rate", f"{dash['completion_rate']}%", c3)
    stat_card(st, "Longest Streak", f"{dash['longest_streak']} days", c4)

    weekly = get_weekly_activity(user_id)
    if not weekly.empty:
        fig = px.bar(weekly, x="week_start", y="workout_count", title="Weekly Workout Activity",
                      color_discrete_sequence=["#3b82f6"])
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.caption("Complete a workout to see your weekly activity chart.")

    reps_df = get_reps_over_time(user_id)
    if not reps_df.empty:
        fig2 = px.line(reps_df, x="date", y="total_reps", title="Reps Over Time", markers=True,
                        color_discrete_sequence=["#22c55e"])
        st.plotly_chart(fig2, use_container_width=True)

    duration_df = get_duration_trend(user_id)
    if not duration_df.empty:
        fig3 = px.line(duration_df, x="date", y="duration_min", title="Workout Duration Trend (minutes)", markers=True,
                        color_discrete_sequence=["#eab308"])
        st.plotly_chart(fig3, use_container_width=True)


# ---------------------------------------------------------------------------
# PAGE: History
# ---------------------------------------------------------------------------
def page_history():
    user_id = st.session_state["user_id"]
    st.subheader("Workout History")

    history = get_history(user_id)
    if not history:
        st.caption("No workouts yet - complete your first session to see it here.")
        return

    for i, ws in enumerate(history):
        status = "✓" if ws.completed else "—"
        total_reps = sum(e.reps_completed for e in ws.exercise_sessions)
        with st.expander(f"Day {len(history) - i} — {ws.date.strftime('%Y-%m-%d %H:%M')} {status}"):
            st.write(f"**Duration:** {ws.duration_seconds // 60} min {ws.duration_seconds % 60}s")
            st.write(f"**Total reps:** {total_reps}")
            st.write(f"**Form summary:** {ws.form_feedback_summary}")
            st.write(f"**XP earned:** {ws.xp_earned} | **Coins earned:** {ws.coins_earned}")
            for es in ws.exercise_sessions:
                st.write(f"- {es.exercise.name}: {es.reps_completed}/{es.reps_target} reps "
                         f"({es.good_form_reps} good form)")


# ---------------------------------------------------------------------------
# PAGE: Profile
# ---------------------------------------------------------------------------
def page_profile():
    user_id = st.session_state["user_id"]
    st.subheader("Your Profile")
    profile = get_profile(user_id)

    if not profile:
        st.warning("No profile set up yet.")
        if st.button("Complete Onboarding"):
            go("onboarding")
            st.rerun()
        return

    with st.form("profile_form"):
        age = st.number_input("Age", min_value=13, max_value=90, value=profile.age or 22)
        goal = st.selectbox("Fitness Goal", VALID_GOALS, index=VALID_GOALS.index(profile.goal) if profile.goal in VALID_GOALS else 0,
                             format_func=lambda g: g.replace("_", " ").title())
        level = st.selectbox("Experience Level", VALID_LEVELS, index=VALID_LEVELS.index(profile.experience_level) if profile.experience_level in VALID_LEVELS else 0,
                              format_func=str.title)
        duration = st.slider("Preferred workout duration (minutes)", 5, 60, profile.preferred_duration_min or 15)
        frequency = st.slider("Workouts per week", 1, 7, profile.workout_frequency_per_week or 3)
        submitted = st.form_submit_button("Save Changes")
    if submitted:
        create_or_update_profile(user_id, age, goal, level, duration, frequency)
        st.success("Profile updated.")


# ---------------------------------------------------------------------------
# PAGE: Settings
# ---------------------------------------------------------------------------
def page_settings():
    st.subheader("Settings")
    st.session_state["voice_enabled"] = st.toggle("Voice Coach", value=st.session_state.get("voice_enabled", True))
    st.caption("When enabled, the AI coach gives short spoken cues during your workout (with a cooldown so it isn't constant).")
    safety_disclaimer(st)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
PUBLIC_PAGES = {"landing": page_landing, "login": page_login, "register": page_register}
PRIVATE_PAGES = {
    "onboarding": page_onboarding,
    "dashboard": page_dashboard,
    "workout_plan": page_workout_plan,
    "exercise_library": page_exercise_library,
    "live_trainer": page_live_trainer,
    "workout_summary": page_workout_summary,
    "progress": page_progress,
    "history": page_history,
    "profile": page_profile,
    "settings": page_settings,
}

page = st.session_state["page"]

if logged_in():
    sidebar_nav()
    (PRIVATE_PAGES.get(page) or page_dashboard)()
else:
    (PUBLIC_PAGES.get(page) or page_landing)()
