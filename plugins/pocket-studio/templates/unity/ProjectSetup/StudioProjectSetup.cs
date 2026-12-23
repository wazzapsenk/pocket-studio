using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.PackageManager;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;
using PackageInfo = UnityEditor.PackageManager.PackageInfo;

namespace Studio.ProjectSetup
{
    /// <summary>
    /// Batch-mode entry points of the new-project run (studio new-project). Each one reads
    /// Library/StudioSetup/plan.json, writes Library/StudioSetup/&lt;phase&gt;.json and ends with EditorApplication.Exit.
    /// It must compile on a bare template before any package is installed, so package APIs are reached by reflection
    /// and reported under "unavailable" when missing.
    /// </summary>
    [InitializeOnLoad]
    public static class StudioProjectSetup
    {
        private const string SetupDir = "Library/StudioSetup";
        private const string InstallPending = "StudioSetup.InstallPending";
        private const string InstallDeadline = "StudioSetup.InstallDeadline";
        private const string InstallLater = "StudioSetup.InstallLater";
        private const string InstallRequestDone = "StudioSetup.InstallRequestDone";
        private const string InstallExpected = "StudioSetup.InstallExpected";
        private const string InstallCurrent = "StudioSetup.InstallCurrent";
        private const string SettingsPending = "StudioSetup.SettingsPending";
        private const string SettingsDeadline = "StudioSetup.SettingsDeadline";
        private const string SettingsNotes = "StudioSetup.SettingsNotes";
        private const string SettingsExpectTmp = "StudioSetup.SettingsExpectTmp";
        private const string SettingsDotweenDone = "StudioSetup.SettingsDotweenDone";
        private const string TmpFolder = "Assets/TextMesh Pro";
        private const string LevelsDir = "Assets/_Game/_Levels";
        private static readonly Regex DemoScene = new Regex("demo|example|showcase|overview", RegexOptions.IgnoreCase);

        [Serializable]
        private class Answers
        {
            public string dimension;
            public string di;
            public string[] platforms;
            public string[] environment;
        }

        [Serializable]
        private class Plan
        {
            public string product_name;
            public string app_id;
            public string company;
            public string pipeline;
            public string[] upm;
            public Answers answers;

            public bool Mobile => answers.platforms != null && answers.platforms.Contains("mobile");
        }

        // Phases that wait across editor ticks keep their state in SessionState: a domain reload (package compile,
        // NuGetForUnity restore, DOTween module setup) wipes update handlers, so the static ctor re-arms them.
        static StudioProjectSetup()
        {
            if (SessionState.GetBool(SettingsPending, false)) Arm(WaitForSettings);
            if (!SessionState.GetBool(InstallPending, false)) return;
            // A reload can land while the request is still resolving (e.g. a git clone) and the request object is lost
            // with it: re-issue the same request. It is idempotent and returns quickly once the packages are in.
            var ids = SessionState.GetString(InstallCurrent, "").Split(new[] { '\n' }, StringSplitOptions.RemoveEmptyEntries);
            EditorApplication.delayCall += () => StartInstall(ids);
        }

        private const double QuietSeconds = 5; // no compile/import for this long counts as settled
        private static double _quietSince;

        private static void Arm(EditorApplication.CallbackFunction wait)
        {
            _quietSince = EditorApplication.timeSinceStartup;
            EditorApplication.update += wait;
        }

        private static bool Settled()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
                _quietSince = EditorApplication.timeSinceStartup;
            return EditorApplication.timeSinceStartup - _quietSince >= QuietSeconds;
        }

        private static bool PastDeadline(string key) =>
            EditorApplication.timeSinceStartup >= SessionState.GetFloat(key, 0f);

        // R3.Unity compiles only against R3.dll, which NuGetForUnity restores from Assets/packages.config. While any
        // assembly fails to compile Unity loads none of the new ones, so NuGetForUnity would never run: install it first.
        private static bool NeedsNuGetRestore(string id) => id.Contains("github.com/Cysharp/R3.git");

        public static void InstallPackages() => Guard("packages", () =>
        {
            var upm = LoadPlan().upm;
            SessionState.SetString(InstallLater, string.Join("\n", upm.Where(NeedsNuGetRestore)));
            SessionState.SetFloat(InstallDeadline, (float)EditorApplication.timeSinceStartup + 1500f);
            StartInstall(upm.Where(id => !NeedsNuGetRestore(id)).ToArray());
        });

        private static void StartInstall(string[] ids)
        {
            SessionState.SetString(InstallCurrent, string.Join("\n", ids));
            var request = Client.AddAndRemove(ids, null);
            SessionState.SetBool(InstallRequestDone, false);
            SessionState.SetBool(InstallPending, true);
            EditorApplication.update += Poll;
            Arm(WaitForInstallSettled);

            void Poll() => Guard("packages", () =>
            {
                if (!request.IsCompleted) return;
                EditorApplication.update -= Poll;
                if (request.Status == StatusCode.Success)
                {
                    SessionState.SetString(InstallExpected, string.Join("\n", request.Result.Select(p => p.name)));
                    SessionState.SetBool(InstallRequestDone, true);
                    AssetDatabase.Refresh(); // nudges batch mode to register and compile the new packages
                    return;
                }
                EditorApplication.update -= WaitForInstallSettled;
                SessionState.EraseBool(InstallPending);
                Finish("packages", new Dictionary<string, object>
                    { { "ok", false }, { "error", request.Error?.message }, { "installed", Installed() } });
            });
        }

        // A resolved request is registered, compiled and reloaded only on later ticks (with quiet gaps in between), and
        // NuGetForUnity restores packages.config when its assembly first loads; wait for all of it.
        private static void WaitForInstallSettled() => Guard("packages", () =>
        {
            var later = SessionState.GetString(InstallLater, "");
            var registered = new HashSet<string>(PackageInfo.GetAllRegisteredPackages().Select(p => p.name));
            var ready = SessionState.GetBool(InstallRequestDone, false)
                        && SessionState.GetString(InstallExpected, "").Split(new[] { '\n' }, StringSplitOptions.RemoveEmptyEntries).All(registered.Contains)
                        && Settled()
                        && (later.Length == 0 || FindType("NugetForUnity.PackageRestorer") != null);
            if (!ready && !PastDeadline(InstallDeadline)) return;
            if (ready && later.Length > 0)
            {
                EditorApplication.update -= WaitForInstallSettled;
                SessionState.EraseString(InstallLater);
                StartInstall(later.Split('\n'));
                return;
            }
            EditorApplication.update -= WaitForInstallSettled;
            SessionState.EraseBool(InstallPending);
            // compile errors here would make every later batch run abort, so they fail the phase
            var error = EditorUtility.scriptCompilationFailed ? "scripts have compile errors after the install (see the log)"
                : later.Length > 0 ? "not installed (NuGetForUnity never loaded): " + later.Replace('\n', ' ')
                : null;
            Finish("packages", new Dictionary<string, object>
            {
                { "ok", error == null }, { "error", error },
                { "installed", Installed() }, { "settled", !PastDeadline(InstallDeadline) },
            });
        });

        public static void ApplySettings() => Guard("settings", () =>
        {
            var plan = LoadPlan();
            var unavailable = new List<string>();

            PlayerSettings.companyName = plan.company;
            PlayerSettings.productName = plan.product_name;
            PlayerSettings.bundleVersion = "0.1.0";
            foreach (var target in Targets(plan))
            {
                PlayerSettings.SetApplicationIdentifier(target, plan.app_id);
                PlayerSettings.SetScriptingBackend(target, ScriptingImplementation.IL2CPP);
            }
            PlayerSettings.colorSpace = ColorSpace.Linear;
            var input = ActiveInputHandler();
            input.intValue = 1; // Input System only
            input.serializedObject.ApplyModifiedPropertiesWithoutUndo();
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneWindows64, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneWindows64, new[] { GraphicsDeviceType.Direct3D11 });
            if (plan.Mobile) PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            EditorSettings.enterPlayModeOptionsEnabled = true;
            ConnectMcp(unavailable);

            var expectTmp = false;
            if (!AssetDatabase.IsValidFolder(TmpFolder))
            {
                var tmp = TryInvoke("TMPro.TMP_PackageResourceImporter", "ImportResources", true, false, false);
                Note(unavailable, "TMPro.TMP_PackageResourceImporter.ImportResources", tmp);
                expectTmp = tmp == null;
            }
            AssetDatabase.SaveAssets();

            // The TMP import is queued for later ticks, and NuGetForUnity restores / package compiles may reload the domain.
            SessionState.SetString(SettingsNotes, string.Join("\n", unavailable));
            SessionState.SetBool(SettingsExpectTmp, expectTmp);
            SessionState.SetFloat(SettingsDeadline, (float)EditorApplication.timeSinceStartup + 600f);
            SessionState.SetBool(SettingsPending, true);
            AssetDatabase.importPackageFailed += OnSettingsImportFailed; // lost on a reload; the deadline covers that
            Arm(WaitForSettings);
        });

        // `studio new-project` registers MCP for Unity over stdio, but the package listens on HTTP until told otherwise,
        // so on a new computer Claude would never reach the Editor. A choice the user already made is left alone.
        private static void ConnectMcp(List<string> unavailable)
        {
            const string useHttp = "MCPForUnity.UseHttpTransport";
            if (!EditorPrefs.HasKey(useHttp)) EditorPrefs.SetBool(useHttp, false);
            else if (EditorPrefs.GetBool(useHttp))
                unavailable.Add("MCP for Unity is set to HTTP on this computer: in Window > MCP for Unity choose Stdio, or register the HTTP server with Claude Code");
        }

        private static void OnSettingsImportFailed(string package, string error)
        {
            SessionState.SetString(SettingsNotes, SessionState.GetString(SettingsNotes, "") + $"\nimport of {package} failed: {error}");
            SessionState.SetBool(SettingsExpectTmp, false);
        }

        private static void WaitForSettings() => Guard("settings", () =>
        {
            var tmpReady = !SessionState.GetBool(SettingsExpectTmp, false) || AssetDatabase.IsValidFolder(TmpFolder);
            if (!(Settled() && tmpReady) && !PastDeadline(SettingsDeadline)) return;

            var unavailable = SessionState.GetString(SettingsNotes, "").Split(new[] { '\n' }, StringSplitOptions.RemoveEmptyEntries).ToList();
            if (!SessionState.GetBool(SettingsDotweenDone, false) && !PastDeadline(SettingsDeadline))
            {
                // DOTween last: its module check looks at what is installed (TMP included); the recompile it may
                // start is waited out (and survives a reload) before exiting.
                // DOTween is an optional extra: nothing to set up when it isn't in the project.
                if (FindType("DG.DOTweenEditor.DOTweenSetup") != null || FindType("DG.DOTweenEditor.UI.DOTweenUtilityWindowModules") != null)
                {
                    var dotween = TryInvoke("DG.DOTweenEditor.DOTweenSetup", "Setup");
                    if (dotween != null)
                        dotween = TryInvoke("DG.DOTweenEditor.UI.DOTweenUtilityWindowModules", "ApplyModulesSettings");
                    Note(unavailable, "DOTween setup (DG.DOTweenEditor.DOTweenSetup.Setup / DOTweenUtilityWindowModules.ApplyModulesSettings)", dotween);
                }
                SessionState.SetString(SettingsNotes, string.Join("\n", unavailable));
                SessionState.SetBool(SettingsDotweenDone, true);
                _quietSince = EditorApplication.timeSinceStartup;
                return;
            }

            EditorApplication.update -= WaitForSettings;
            AssetDatabase.importPackageFailed -= OnSettingsImportFailed;
            SessionState.EraseBool(SettingsPending);
            if (!AssetDatabase.IsValidFolder(TmpFolder)) unavailable.Add("TMP Essentials missing after the wait (" + TmpFolder + ")");
            if (PastDeadline(SettingsDeadline))
                unavailable.Add("editor did not settle within 600 s" + (SessionState.GetBool(SettingsDotweenDone, false) ? "" : "; DOTween setup skipped"));
            FinishSettings(unavailable);
        });

        private static void FinishSettings(List<string> unavailable)
        {
            AssetDatabase.SaveAssets();
            Finish("settings", new Dictionary<string, object>
            {
                { "ok", true }, { "unavailable", unavailable },
                { "tmpEssentials", AssetDatabase.IsValidFolder(TmpFolder) },
            });
        }

        public static void CreateScenes() => Guard("scenes", () =>
        {
            var plan = LoadPlan();
            var unavailable = new List<string>();
            Directory.CreateDirectory(LevelsDir);
            AssetDatabase.Refresh();

            ConvertMaterials(plan, unavailable);
            var scenes = new[] { CreateBootstrap(plan, unavailable), CreateMainMenu(plan, unavailable), CreateTestLevel(plan, unavailable) };
            EditorBuildSettings.scenes = scenes.Select(path => new EditorBuildSettingsScene(path, true)).ToArray();
            AssetDatabase.SaveAssets();
            Finish("scenes", new Dictionary<string, object> { { "ok", true }, { "scenes", scenes }, { "unavailable", unavailable } });
        });

        public static void Verify() => Guard("verify", () =>
        {
            var plan = LoadPlan();
            var appIds = new Dictionary<string, object>();
            var backends = new Dictionary<string, object>();
            foreach (var target in Targets(plan))
            {
                appIds[target.TargetName] = PlayerSettings.GetApplicationIdentifier(target);
                backends[target.TargetName] = PlayerSettings.GetScriptingBackend(target).ToString();
            }
            Finish("verify", new Dictionary<string, object>
            {
                { "ok", true },
                { "companyName", PlayerSettings.companyName },
                { "productName", PlayerSettings.productName },
                { "appIds", appIds },
                { "backends", backends },
                { "colorSpace", PlayerSettings.colorSpace.ToString() },
                { "activeInputHandler", ActiveInputHandler().intValue },
                { "windowsApis", PlayerSettings.GetGraphicsAPIs(BuildTarget.StandaloneWindows64).Select(api => api.ToString()) },
                { "scenes", EditorBuildSettings.scenes.Select(scene => scene.path) },
                { "packages", Installed() },
                { "compileFailed", EditorUtility.scriptCompilationFailed },
                { "pinkMaterials", PinkMaterials() },
            });
        });

        // ---------- scenes ----------

        private static string CreateBootstrap(Plan plan, List<string> unavailable)
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var zenject = plan.answers.di == "zenject";
            var rootName = plan.answers.di switch
            {
                "zenject" => "Game.Core.GameInstaller",
                "vcontainer" => "Game.Core.GameLifetimeScope",
                _ => "Game.Core.GameBootstrap",
            };
            var rootType = FindType(rootName);
            if (rootType == null)
            {
                unavailable.Add(rootName);
                return Save(scene, "Bootstrap");
            }

            var go = new GameObject(zenject ? "SceneContext" : rootType.Name);
            var root = go.AddComponent(rootType);
            if (zenject)
            {
                var contextType = FindType("Zenject.SceneContext");
                if (contextType == null) unavailable.Add("Zenject.SceneContext");
                else
                {
                    var context = new SerializedObject(go.AddComponent(contextType));
                    var installers = context.FindProperty("_monoInstallers");
                    installers.arraySize = 1;
                    installers.GetArrayElementAtIndex(0).objectReferenceValue = root;
                    context.ApplyModifiedPropertiesWithoutUndo();
                }
            }

            return Save(scene, "Bootstrap");
        }

        private static string CreateMainMenu(Plan plan, List<string> unavailable)
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var camera = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener)) { tag = "MainCamera" };
            camera.GetComponent<Camera>().orthographic = plan.answers.dimension == "2d";
            var eventSystem = FindType("UnityEngine.EventSystems.EventSystem");
            var inputModule = FindType("UnityEngine.InputSystem.UI.InputSystemUIInputModule");
            if (eventSystem == null || inputModule == null)
                unavailable.Add("EventSystem / UnityEngine.InputSystem.UI.InputSystemUIInputModule");
            else
                new GameObject("EventSystem", eventSystem, inputModule);
            return Save(scene, "MainMenu");
        }

        private static string CreateTestLevel(Plan plan, List<string> unavailable)
        {
            var path = LevelsDir + "/TestLevel.unity";
            AssetDatabase.DeleteAsset(path); // a resumed run rebuilds it
            var packAssets = PackAssets(plan.answers.environment);
            // matched on the whole path: packs often keep their showcase as Demos/<PackName>.unity
            var demo = packAssets.Where(p => p.EndsWith(".unity", StringComparison.OrdinalIgnoreCase) && DemoScene.IsMatch(p))
                                 .OrderBy(p => p, StringComparer.Ordinal).FirstOrDefault();
            Scene scene;
            if (demo != null && AssetDatabase.CopyAsset(demo, path))
                scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            else
            {
                scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
                var prefabs = packAssets.Where(p => p.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase))
                                        .OrderBy(p => p, StringComparer.Ordinal)
                                        .Select(AssetDatabase.LoadAssetAtPath<GameObject>)
                                        .Where(p => p != null).Take(20).ToList();
                if (prefabs.Count > 0) PlaceOnGrid(prefabs);
                else if (plan.answers.dimension != "2d")
                    GameObject.CreatePrimitive(PrimitiveType.Plane).transform.localScale = Vector3.one * 5f; // 50 m of floor
                if (prefabs.Count == 0 && plan.answers.environment is { Length: > 0 })
                    unavailable.Add("environment pack scene or prefabs (TestLevel has no pack content)");
            }

            var camera = Camera.main != null ? Camera.main : Object.FindAnyObjectByType<Camera>();
            if (camera == null)
                camera = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener)) { tag = "MainCamera" }.GetComponent<Camera>();
            var fly = FindType("Game.Core.DebugFlyCamera");
            if (fly == null) unavailable.Add("Game.Core.DebugFlyCamera");
            else if (camera.GetComponent(fly) == null) camera.gameObject.AddComponent(fly);
            EditorSceneManager.SaveScene(scene, path);
            return path;
        }

        private static void PlaceOnGrid(List<GameObject> prefabs)
        {
            var instances = prefabs.Select(p => (GameObject)PrefabUtility.InstantiatePrefab(p)).ToList();
            if (instances.Count == 0) return;
            var cell = instances.Select(i => WorldBounds(i).size).Max(s => Mathf.Max(s.x, s.z)) + 1f;
            var columns = Mathf.CeilToInt(Mathf.Sqrt(instances.Count));
            for (var i = 0; i < instances.Count; i++)
                instances[i].transform.position = new Vector3(i % columns * cell, 0f, i / columns * cell);

            var middle = (columns - 1) * cell * 0.5f;
            var camera = Camera.main;
            if (camera == null) return;
            camera.transform.position = new Vector3(middle, cell * 1.5f, -cell);
            camera.transform.LookAt(new Vector3(middle, 0f, middle));
        }

        private static Bounds WorldBounds(GameObject go)
        {
            var renderers = go.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0) return new Bounds(go.transform.position, Vector3.one);
            var bounds = renderers[0].bounds;
            foreach (var r in renderers) bounds.Encapsulate(r.bounds);
            return bounds;
        }

        private static string Save(Scene scene, string name)
        {
            var path = $"{LevelsDir}/{name}.unity";
            EditorSceneManager.SaveScene(scene, path);
            return path;
        }

        private static void ConvertMaterials(Plan plan, List<string> unavailable)
        {
            if (plan.pipeline == "hdrp")
            {
                unavailable.Add("HDRP material conversion: run Window > Rendering > HDRP Wizard > Convert All Built-in Materials to HDRP");
                return;
            }
            // Only the synchronous material upgraders: the Readonly* converters run async searches that crash the
            // editor on exit (seen with URP 17.6). 2D has no public synchronous one, so its internal type is used.
            const string converters = "UnityEditor.Rendering.Universal.Converters";
            if (plan.answers.dimension != "2d")
            {
                Note(unavailable, converters + ".RunInBatchMode(BuiltInToURP, Material)",
                    TryInvoke(converters, "RunInBatchMode", "BuiltInToURP", new List<string> { "Material" }, true));
                return;
            }
            var shader2D = FindType("UnityEditor.Rendering.Universal.BuiltInToURP2DShaderConverter");
            Note(unavailable, converters + ".RunInBatchMode(BuiltInToURP2DShaderConverter)", shader2D == null
                ? "type not found"
                : TryInvoke(converters, "RunInBatchMode", new List<Type> { shader2D }));
        }

        // ---------- environment pack contents ----------

        /// <summary>Asset paths the environment packs imported, found from the GUIDs inside each .unitypackage (or .zip holding one).</summary>
        private static List<string> PackAssets(string[] packs)
        {
            var guids = new HashSet<string>();
            foreach (var pack in packs ?? Array.Empty<string>())
            {
                if (!File.Exists(pack)) continue;
                using var file = File.OpenRead(pack);
                if (!pack.EndsWith(".zip", StringComparison.OrdinalIgnoreCase)) ReadTarGuids(file, guids);
                else
                {
                    using var zip = new ZipArchive(file, ZipArchiveMode.Read);
                    foreach (var entry in zip.Entries.Where(e => e.FullName.EndsWith(".unitypackage", StringComparison.OrdinalIgnoreCase)))
                    {
                        using var stream = entry.Open();
                        ReadTarGuids(stream, guids);
                    }
                }
            }
            return guids.Select(AssetDatabase.GUIDToAssetPath).Where(p => !string.IsNullOrEmpty(p)).Distinct().ToList();
        }

        private static void ReadTarGuids(Stream raw, HashSet<string> guids)
        {
            using var tar = new GZipStream(raw, CompressionMode.Decompress, true);
            var header = new byte[512];
            var skip = new byte[81920];
            while (ReadFully(tar, header, header.Length) == header.Length && header[0] != 0)
            {
                var name = Encoding.ASCII.GetString(header, 0, 100).Split('\0')[0];
                var size = Encoding.ASCII.GetString(header, 124, 12).Trim('\0', ' ');
                var guid = name.StartsWith("./") ? name.Substring(2) : name;
                guid = guid.Split('/')[0];
                if (guid.Length == 32) guids.Add(guid);
                for (var left = (size.Length == 0 ? 0 : Convert.ToInt64(size, 8) + 511) / 512 * 512; left > 0;)
                {
                    var read = ReadFully(tar, skip, (int)Math.Min(left, skip.Length));
                    if (read == 0) return;
                    left -= read;
                }
            }
        }

        private static int ReadFully(Stream stream, byte[] buffer, int count)
        {
            var total = 0;
            for (int read; total < count && (read = stream.Read(buffer, total, count - total)) > 0;) total += read;
            return total;
        }

        // ---------- checks ----------

        private static List<string> PinkMaterials()
        {
            var gpu = SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null; // isSupported is meaningless without a device
            var srp = GraphicsSettings.defaultRenderPipeline != null;
            return AssetDatabase.FindAssets("t:Material", new[] { "Assets" }).Select(AssetDatabase.GUIDToAssetPath)
                .Where(path =>
                {
                    var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                    if (material == null) return false;
                    var shader = material.shader;
                    return shader == null || shader.name == "Hidden/InternalErrorShader" || (gpu && !shader.isSupported)
                           || (srp && IsBuiltInLit(shader.name));
                })
                .ToList();
        }

        // Built-in pipeline shaders render pink under URP/HDRP even though they compile.
        private static bool IsBuiltInLit(string shader) =>
            shader == "Standard" || shader == "Standard (Specular setup)" || shader.StartsWith("Legacy Shaders/");

        // ---------- plumbing ----------

        private static IEnumerable<NamedBuildTarget> Targets(Plan plan) =>
            plan.Mobile
                ? new[] { NamedBuildTarget.Standalone, NamedBuildTarget.Android, NamedBuildTarget.iOS }
                : new[] { NamedBuildTarget.Standalone };

        private static SerializedProperty ActiveInputHandler()
        {
            var settings = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
            return settings.FindProperty("activeInputHandler")
                   ?? throw new InvalidOperationException("ProjectSettings.asset has no activeInputHandler property");
        }

        private static List<string> Installed() =>
            PackageInfo.GetAllRegisteredPackages().Select(p => p.packageId).OrderBy(id => id, StringComparer.Ordinal).ToList();

        private static Plan LoadPlan()
        {
            var plan = JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(SetupDir, "plan.json")));
            if (plan?.answers == null) throw new InvalidDataException(SetupDir + "/plan.json has no answers");
            return plan;
        }

        private static Type FindType(string fullName) =>
            AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType(fullName, false)).FirstOrDefault(t => t != null);

        /// <summary>Calls a static method by name; returns null on success, else why it could not run.</summary>
        private static string TryInvoke(string typeName, string methodName, params object[] args)
        {
            var type = FindType(typeName);
            if (type == null) return "type not found";
            var method = type.GetMethods(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)
                .FirstOrDefault(m => m.Name == methodName && Fits(m.GetParameters(), args));
            if (method == null) return "method not found";
            var parameters = method.GetParameters();
            try
            {
                method.Invoke(null, parameters.Select((p, i) => i < args.Length ? args[i] : p.DefaultValue).ToArray());
                return null;
            }
            catch (TargetInvocationException e)
            {
                Debug.LogException(e.InnerException ?? e);
                return "threw " + (e.InnerException ?? e).Message;
            }
        }

        private static bool Fits(ParameterInfo[] parameters, object[] args) =>
            parameters.Length >= args.Length
            && parameters.Skip(args.Length).All(p => p.IsOptional)
            && args.Select((a, i) => a == null || parameters[i].ParameterType.IsInstanceOfType(a)).All(fit => fit);

        private static void Note(List<string> unavailable, string what, string failure)
        {
            if (failure != null) unavailable.Add($"{what}: {failure}");
        }

        private static void Guard(string phase, Action body)
        {
            try
            {
                body();
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                Finish(phase, new Dictionary<string, object> { { "ok", false }, { "error", e.ToString() } });
            }
        }

        private static void Finish(string phase, Dictionary<string, object> result)
        {
            Directory.CreateDirectory(SetupDir);
            File.WriteAllText(Path.Combine(SetupDir, phase + ".json"), Json(result));
            EditorApplication.Exit(result.TryGetValue("ok", out var ok) && ok is true ? 0 : 1);
        }

        private static string Json(object value)
        {
            switch (value)
            {
                case null: return "null";
                case string s:
                    var sb = new StringBuilder("\"");
                    foreach (var c in s)
                    {
                        if (c == '"' || c == '\\') sb.Append('\\').Append(c);
                        else if (c < ' ') sb.Append("\\u").Append(((int)c).ToString("x4"));
                        else sb.Append(c);
                    }
                    return sb.Append('"').ToString();
                case bool b: return b ? "true" : "false";
                case int or long or float or double: return Convert.ToString(value, CultureInfo.InvariantCulture);
                case IDictionary<string, object> map: return "{" + string.Join(",", map.Select(kv => Json(kv.Key) + ":" + Json(kv.Value))) + "}";
                case IEnumerable list: return "[" + string.Join(",", list.Cast<object>().Select(Json)) + "]";
                default: return Json(value.ToString());
            }
        }
    }
}
