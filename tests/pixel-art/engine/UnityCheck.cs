// Editor check for engine_export.py output. Copy to Assets/Editor/ of a throwaway project with
// each asset in Assets/Art/<asset>/ (sheet.png, sheet.png.meta, *.anim, sheet.json), then:
//   Unity -batchmode -quit -projectPath <p> -executeMethod UnityCheck.Run -dzResult <file> -dzPpu 16
// Add -nographics to skip the pixel comparison. Writes {"ok","checks","failures","rendered","inexactPixels"}.
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

public static class UnityCheck
{
    [System.Serializable] class R { public int x, y, w, h; }
    [System.Serializable] class Frame { public string filename; public R frame; public int duration; public int[] pivot; }
    [System.Serializable] class Tag { public string name, direction; public int from, to; public bool loop; }
    [System.Serializable] class Size { public int w, h; }
    [System.Serializable] class Meta { public Tag[] frameTags; public string usage; public Size size; }
    [System.Serializable] class Sheet { public Frame[] frames; public Meta meta; }
    [System.Serializable] class Result { public bool ok; public int checks; public bool rendered; public int inexactPixels; public List<string> failures = new List<string>(); }

    static Result result = new Result();

    static void Check(bool condition, string message)
    {
        result.checks++;
        if (!condition) result.failures.Add(message);
    }

    static string Arg(string name, string fallback)
    {
        var args = System.Environment.GetCommandLineArgs();
        int i = System.Array.IndexOf(args, name);
        return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
    }

    static List<int> Order(Tag tag)
    {
        var order = Enumerable.Range(tag.from, tag.to - tag.from + 1).ToList();
        if (tag.direction == "reverse") order.Reverse();
        else if (tag.direction == "pingpong") for (int i = tag.to - 1; i > tag.from; i--) order.Add(i);
        return order;
    }

    public static void Run()
    {
        int ppu = int.Parse(Arg("-dzPpu", "16"));
        bool render = SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Null;
        foreach (var dir in Directory.GetDirectories("Assets/Art").Select(d => d.Replace('\\', '/')))
        {
            var sheet = JsonUtility.FromJson<Sheet>(File.ReadAllText(dir + "/sheet.json"));
            var asset = Path.GetFileName(dir);
            var path = dir + "/sheet.png";
            var importer = (TextureImporter)AssetImporter.GetAtPath(path);
            Check(importer.textureType == TextureImporterType.Sprite && importer.spriteImportMode == SpriteImportMode.Multiple, asset + ": not Sprite Multiple");
            Check(importer.filterMode == FilterMode.Point, asset + ": filter is not Point");
            Check(importer.textureCompression == TextureImporterCompression.Uncompressed, asset + ": compressed");
            Check(!importer.mipmapEnabled, asset + ": mipmaps enabled");
            Check(importer.spritePixelsPerUnit == ppu, asset + ": pixels per unit");
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            Check(texture.width == sheet.meta.size.w && texture.height == sheet.meta.size.h, asset + ": imported size");
            Check(texture.format == TextureFormat.RGBA32, asset + ": format " + texture.format);
            var sprites = AssetDatabase.LoadAllAssetsAtPath(path).OfType<Sprite>().ToDictionary(s => s.name);
            Check(sprites.Count == sheet.frames.Length, asset + ": sprite count " + sprites.Count);
            var source = new Texture2D(2, 2);
            source.LoadImage(File.ReadAllBytes(path));
            foreach (var f in sheet.frames)
            {
                if (!sprites.TryGetValue(f.filename, out var sprite)) { Check(false, asset + ": missing sprite " + f.filename); continue; }
                var rect = new Rect(f.frame.x, sheet.meta.size.h - f.frame.y - f.frame.h, f.frame.w, f.frame.h);
                Check(sprite.rect == rect, $"{asset}/{f.filename}: rect {sprite.rect}");
                var pivot = sheet.meta.usage == "tile" ? new Vector2(f.frame.w / 2f, f.frame.h / 2f) : new Vector2(f.pivot[0], f.frame.h - f.pivot[1]);
                Check(Vector2.Distance(sprite.pivot, pivot) < 1e-4f, $"{asset}/{f.filename}: pivot {sprite.pivot} != {pivot}");
                if (render) Compare(asset + "/" + f.filename, sprite, pivot, source, rect, ppu);
            }
            if (sheet.meta.usage == "tile") continue;
            var holder = new GameObject("probe", typeof(SpriteRenderer), typeof(Animator));
            var renderer = holder.GetComponent<SpriteRenderer>();
            foreach (var tag in sheet.meta.frameTags)
            {
                var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>($"{dir}/{asset}_{tag.name}.anim");
                if (clip == null) { Check(false, $"{asset}: clip {tag.name} did not load"); continue; }
                var order = Order(tag);
                int total = order.Sum(i => sheet.frames[i].duration);
                Check(Mathf.Abs(clip.length - total / 1000f) < 1e-4f, $"{asset}/{tag.name}: length {clip.length} != {total} ms");
                Check(AnimationUtility.GetAnimationClipSettings(clip).loopTime == tag.loop && clip.isLooping == tag.loop, $"{asset}/{tag.name}: loop flag");
                var binding = AnimationUtility.GetObjectReferenceCurveBindings(clip);
                Check(binding.Length == 1 && binding[0].type == typeof(SpriteRenderer) && binding[0].propertyName == "m_Sprite", $"{asset}/{tag.name}: binding");
                var keys = AnimationUtility.GetObjectReferenceCurve(clip, binding[0]);
                Check(keys.All(k => k.value is Sprite), $"{asset}/{tag.name}: a key does not reference a sprite");
                // Evaluate the clip the way an Animator plays it (AnimationClip.SampleAnimation and
                // AnimationMode leave SpriteRenderer.sprite unset in batchmode, even for API-made clips).
                var graph = PlayableGraph.Create("check");
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                var playable = AnimationClipPlayable.Create(graph, clip);
                AnimationPlayableOutput.Create(graph, "out", holder.GetComponent<Animator>()).SetSourcePlayable(playable);
                string Shown(int ms)
                {
                    renderer.sprite = null;
                    playable.SetTime((ms + 0.25) / 1000.0);
                    graph.Evaluate();
                    return renderer.sprite ? renderer.sprite.name : "null";
                }
                int start = 0;
                foreach (int i in order)  // both ends and the middle of every frame's interval
                {
                    foreach (int ms in new[] { start, start + sheet.frames[i].duration / 2, start + sheet.frames[i].duration - 1 })
                        Check(Shown(ms) == sheet.frames[i].filename, $"{asset}/{tag.name} at {ms} ms shows {Shown(ms)}, expected {sheet.frames[i].filename}");
                    start += sheet.frames[i].duration;
                }
                var after = sheet.frames[tag.loop ? order[0] : order[order.Count - 1]].filename;  // wraps or holds
                Check(Shown(total + 5) == after, $"{asset}/{tag.name} after the end shows {Shown(total + 5)}, expected {after}");
                graph.Destroy();
            }
            Object.DestroyImmediate(holder);
        }
        result.ok = result.failures.Count == 0;
        result.rendered = render;
        File.WriteAllText(Arg("-dzResult", "unity-check.json"), JsonUtility.ToJson(result));
        EditorApplication.Exit(result.ok ? 0 : 1);
    }

    // Draw the sprite with an orthographic camera at 4 screen pixels per texel and compare every
    // pixel with the atlas, framed around the expected pivot: proves slicing, pivot placement and
    // point filtering in a real render.
    static void Compare(string label, Sprite sprite, Vector2 pivot, Texture2D source, Rect rect, int ppu)
    {
        const int scale = 4;
        int w = (int)rect.width, h = (int)rect.height;
        var go = new GameObject("render", typeof(SpriteRenderer));
        go.GetComponent<SpriteRenderer>().sprite = sprite;
        var cam = new GameObject("camera", typeof(Camera)).GetComponent<Camera>();
        cam.orthographic = true;
        cam.orthographicSize = h / (2f * ppu);
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color32(255, 0, 255, 255);
        cam.transform.position = new Vector3((w / 2f - pivot.x) / ppu, (h / 2f - pivot.y) / ppu, -10);  // expected pivot
        var target = new RenderTexture(w * scale, h * scale, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        cam.targetTexture = target;
        cam.Render();
        RenderTexture.active = target;
        var shot = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
        shot.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
        RenderTexture.active = null;
        int wrong = 0;
        for (int y = 0; y < target.height; y++)
            for (int x = 0; x < target.width; x++)
            {
                Color32 texel = source.GetPixel((int)rect.x + x / scale, (int)rect.y + y / scale);
                Color32 want = texel.a == 255 ? texel : new Color32(255, 0, 255, 255);
                Color32 got = shot.GetPixel(x, y);
                if (got.r != want.r || got.g != want.g || got.b != want.b) result.inexactPixels++;  // reported; up to 1/255 tolerated
                if (Mathf.Abs(got.r - want.r) > 1 || Mathf.Abs(got.g - want.g) > 1 || Mathf.Abs(got.b - want.b) > 1) wrong++;
            }
        Check(wrong == 0, $"{label}: {wrong} rendered pixels differ from the atlas");
        cam.targetTexture = null;
        Object.DestroyImmediate(target);
        Object.DestroyImmediate(shot);
        Object.DestroyImmediate(cam.gameObject);
        Object.DestroyImmediate(go);
    }
}
