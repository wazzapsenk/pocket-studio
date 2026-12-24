using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Every line the player reads. {0} and {1} are filled in by the game.</summary>
    [CreateAssetMenu(menuName = "Light Shy/Game Text")]
    public sealed class GameText : ScriptableObject
    {
        [Header("Why a ship was wrecked")]
        public string beamOff = "Your light was calm. Too calm.";
        public string outOfReach = "Right idea. Too far away.";
        public string wrongDirection = "Lovely beam. Wrong direction.";
        public string tooLate = "Right rock. Too late.";

        [Header("Night")]
        public string shipsToCome = "Ships to come: {0}";
        public string won = "Ships home: {0} of {1}";
        public string lost = "The harbour has asked you to stop.";
        public string restartPrompt = "Press R, Enter or gamepad A to play again";

        [Header("Practice and pause")]
        public string practice = "Practice: no ships. Light any rock.";
        public string paused = "Paused";
        [TextArea] public string controls = "WASD / arrows: run    Shift: creep    R: restart    P: practice    Esc: pause\nGamepad    stick: creep / run    Y: restart    View: practice    Menu: pause";

        [Header("Speech")]
        public string moo = "Moo.";
        public string cheer = "Hooray!";

        public string For(WreckCause cause) => cause switch
        {
            WreckCause.BeamOff => beamOff,
            WreckCause.OutOfReach => outOfReach,
            WreckCause.WrongDirection => wrongDirection,
            _ => tooLate,
        };
    }
}
