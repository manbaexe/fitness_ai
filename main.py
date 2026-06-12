"""CLI entry point for the Fitness AI chatbot."""

from agent import create_chat, send_message
from services.user_service import get_user_by_name, create_user


def onboard_user() -> dict:
    """Interactive onboarding for new users."""
    print("\n🏋️ Welcome to FitBot! Let's set up your profile.\n")

    name = input("What's your name? ").strip()
    if not name:
        print("Name is required.")
        return None

    # Check if user already exists
    existing = get_user_by_name(name)
    if existing:
        print(f"Welcome back, {name}! ✅")
        return existing

    print(f"\nNice to meet you, {name}! I need a few details to calculate your macros.\n")

    age = int(input("Age: "))
    weight_kg = float(input("Weight (kg): "))
    height_cm = float(input("Height (cm): "))

    print("\nActivity levels: sedentary, light, moderate, active, very_active")
    activity_level = input("Activity level: ").strip().lower()

    print("\nGoals: cut (lose fat), maintain, bulk (gain muscle)")
    goal = input("Goal: ").strip().lower()

    user = create_user(
        name=name,
        age=age,
        weight_kg=weight_kg,
        height_cm=height_cm,
        activity_level=activity_level,
        goal=goal,
    )

    if user:
        print(f"\n✅ Profile created! Your daily targets:")
        print(f"   Calories: {user['tdee']:.0f} kcal")
        print(f"   Protein:  {user['protein_target']:.0f}g")
        print(f"   Carbs:    {user['carbs_target']:.0f}g")
        print(f"   Fat:      {user['fat_target']:.0f}g")
    else:
        print("❌ Failed to create profile. Check your connection.")

    return user


def main():
    """Run the chatbot REPL."""
    user = onboard_user()
    if not user:
        return

    user_id = user["id"]
    chat = create_chat()

    print("\n" + "─" * 50)
    print("💬 FitBot is ready! Tell me what you ate, ask about your macros,")
    print("   or type 'quit' to exit.")
    print("─" * 50 + "\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye! 👋")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Bye! 👋")
            break

        try:
            reply = send_message(chat, user_input, user_id)
            print(f"\nFitBot: {reply}\n")
        except Exception as e:
            print(f"\n❌ Error: {e}\n")


if __name__ == "__main__":
    main()
