import cv2
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks
from skimage.feature import hog
from skimage.morphology import skeletonize
from scipy.stats import mannwhitneyu
from sklearn.cluster import MiniBatchKMeans, AgglomerativeClustering
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
import json
import os
import pandas as pd

# העמוד הראשון בכל יריעת עור (17 יריעות), לפי התפרים הנראים בתמונה - לבדוק מול הספרות
SHEET_FIRST_COLUMNS = (1, 4, 8, 12, 16, 20, 23, 26, 28, 31, 34, 37, 40, 44, 47, 50, 53)


# ==========================================
# 1. חיתוך המגילה הארוכה לעמודים/טורים בודדים
# ==========================================
def split_scroll_into_columns(scroll_image_path, output_dir="extracted_columns", min_col_width=350):
    """
    מקבלת תמונה של המגילה (מספר רצועות קלף על רקע כהה) ומחלקת אותה לעמודים/טורים
    לפי הרווחים האנכיים בין הטורים. העמודים ממוספרים בסדר הקריאה: מימין לשמאל, מהרצועה העליונה למטה.
    """
    os.makedirs(output_dir, exist_ok=True)

    # טעינת התמונה הגדולה
    original = cv2.imread(scroll_image_path, cv2.IMREAD_UNCHANGED)
    if original is None:
        print(f"שגיאה: לא ניתן שטוען את התמונה {scroll_image_path}")
        return []
    img = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY) if original.ndim == 3 else original

    print("מחשב חלוקת עמודים...")

    # מסכת קלף (בהיר) מול הרקע הכהה, ואיתור הרצועות האופקיות של המגילה
    parchment = (cv2.GaussianBlur(img, (0, 0), 15) > 90).astype(np.uint8)
    is_strip_row = parchment.sum(axis=1) > 0.2 * img.shape[1]
    edges = np.diff(np.r_[0, is_strip_row.astype(int), 0])
    strips = [(y1, y2) for y1, y2 in zip(np.where(edges == 1)[0], np.where(edges == -1)[0])
              if (y2 - y1) > 300]

    extracted_paths = []
    for y1, y2 in strips:
        strip = img[y1:y2]
        strip_original = original[y1:y2]
        mask = parchment[y1:y2]

        # גבולות הרצועה בציר האופקי
        xs = np.where(mask.sum(axis=0) > 0.3 * (y2 - y1))[0]
        x_start, x_end = xs[0], xs[-1] + 1
        strip = strip[:, x_start:x_end]
        strip_original = strip_original[:, x_start:x_end]
        mask = mask[:, x_start:x_end]

        # דיו: סף אדפטיבי, רק בתוך הקלף (הרחק משולי הקלף הקרועים)
        ink = cv2.adaptiveThreshold(
            cv2.GaussianBlur(strip, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 25, 12
        )
        ink = ((ink > 0) & (cv2.erode(mask, np.ones((41, 41), np.uint8)) > 0)).astype(np.uint8)

        # הסרת כתמים ותפרים: רכיבים קשירים שגבוהים בהרבה מאות בודדת
        _, cc_labels, cc_stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
        too_tall = cc_stats[:, cv2.CC_STAT_HEIGHT] > 60
        too_tall[0] = False
        ink[too_tall[cc_labels]] = 0

        # פרופיל אנכי של צפיפות הדיו (Vertical Projection Profile), מוחלק
        profile = ink.sum(axis=0) / np.maximum(mask.sum(axis=0), 1)
        profile = uniform_filter1d(profile, 25)

        # המרווחים בין הטורים הם נקודות המינימום של הפרופיל
        gaps, _ = find_peaks(-profile, distance=min_col_width, prominence=0.25 * np.median(profile))
        bounds = np.r_[0, gaps, strip.shape[1]]

        # עברית נקראת מימין לשמאל - הטור הימני ביותר הוא הראשון
        for x1, x2 in zip(bounds[:-1][::-1], bounds[1:][::-1]):
            if (x2 - x1) < min_col_width:  # סינון שוליים צרים מדי
                continue
            # PNG ללא דחיסה מאבדת, בפיקסלים ובצבע של תמונת המקור
            col_path = os.path.join(output_dir, f"col_{len(extracted_paths) + 1:02d}.png")
            cv2.imwrite(col_path, strip_original[:, x1:x2])
            extracted_paths.append(col_path)

    print(f"נוצרו {len(extracted_paths)} עמודים/טורים בתיקייה '{output_dir}'.")
    return extracted_paths


# ==========================================
# 2. פילוח אותיות מתוך עמוד
# ==========================================
def extract_letter_patches(image_path, min_size=(5, 8), max_size=(45, 40), min_area=25, patch_size=32):
    """
    מחזירה את הרכיבים הקשירים בגודל של אות, כל אחד מנורמל לריבוע תוך שמירה על יחס הממדים.
    """
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return []

    # מתעלמים מהרקע הכהה ומשולי הקלף הקרועים
    parchment = (cv2.GaussianBlur(img, (0, 0), 15) > 90).astype(np.uint8)
    parchment = cv2.erode(parchment, np.ones((41, 41), np.uint8))

    thresh = cv2.adaptiveThreshold(
        cv2.GaussianBlur(img, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 25, 12
    )
    thresh[parchment == 0] = 0

    n, cc_labels, stats, _ = cv2.connectedComponentsWithStats(thresh, connectivity=8)

    patches = []
    inner = patch_size - 8
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (min_size[0] <= w <= max_size[0] and min_size[1] <= h <= max_size[1] and area >= min_area):
            continue
        crop = (cc_labels[y:y + h, x:x + w] == i).astype(np.uint8) * 255
        scale = inner / max(w, h)
        resized = cv2.resize(crop, (max(1, round(w * scale)), max(1, round(h * scale))),
                             interpolation=cv2.INTER_AREA)
        patch = np.zeros((patch_size, patch_size), np.uint8)
        oy = (patch_size - resized.shape[0]) // 2
        ox = (patch_size - resized.shape[1]) // 2
        patch[oy:oy + resized.shape[0], ox:ox + resized.shape[1]] = resized
        patches.append(patch)

    return patches


# ==========================================
# 3. חילוץ מאפיינים וחישוב פרופיל
# ==========================================
def compute_hog_features(patches):
    return np.array([
        hog(patch, orientations=8, pixels_per_cell=(8, 8), cells_per_block=(1, 1), visualize=False)
        for patch in patches
    ], dtype=np.float32)


def compute_page_signatures(features, page_ids, n_pages, n_shapes=80):
    """
    בונה "מילון צורות" (k-means על כל האותיות במגילה) ומחזירה לכל עמוד את התפלגות הצורות שלו,
    מתוקננת (z-score) על פני העמודים - כך שנשאר רק מה ששונה בין העמודים.
    """
    kmeans = MiniBatchKMeans(n_shapes, random_state=0, n_init=3, batch_size=4096).fit(features)
    shape_ids = kmeans.labels_

    hist = np.array([
        np.bincount(shape_ids[page_ids == p], minlength=n_shapes) / max((page_ids == p).sum(), 1)
        for p in range(n_pages)
    ])
    return signatures_from_hist(hist), hist, shape_ids


def signatures_from_hist(hist):
    signatures = np.sqrt(hist / hist.sum(axis=1, keepdims=True))
    return (signatures - signatures.mean(axis=0)) / (signatures.std(axis=0) + 1e-9)


def cluster_pages(signatures, n_writers=2):
    return AgglomerativeClustering(n_writers, linkage='ward').fit_predict(signatures)


# ==========================================
# 4. בדיקת יציבות: השמטת צורות וחלוקה מחדש
# ==========================================
def clustering_stability(hist, groups, n_writers=2, n_random=500, seed=0):
    """
    בודקת אם החלוקה לקבוצות תלויה בצורות בודדות:
    1. Leave-one-out - בכל פעם משמיטים צורה אחת ומחלקים מחדש.
    2. מבחן מחמיר - בכל פעם משאירים רק חצי אקראי מהצורות.
    מחזירה את ההסכמה (ARI) עם החלוקה המלאה בכל הרצה, ומטריצת קונצנזוס:
    באיזה שיעור מההרצות כל זוג עמודים נפל באותה קבוצה.
    """
    n_pages, n_shapes = hist.shape
    rng = np.random.default_rng(seed)

    def run(keep):
        new_groups = cluster_pages(signatures_from_hist(hist[:, keep]), n_writers)
        return adjusted_rand_score(groups, new_groups), new_groups[:, None] == new_groups[None, :]

    loo = [run(np.arange(n_shapes) != k) for k in range(n_shapes)]
    half = [run(rng.permutation(n_shapes) < n_shapes // 2) for _ in range(n_random)]

    loo_ari = np.array([ari for ari, _ in loo])
    half_ari = np.array([ari for ari, _ in half])
    loo_consensus = np.mean([same for _, same in loo], axis=0)
    half_consensus = np.mean([same for _, same in half], axis=0)
    return loo_ari, half_ari, loo_consensus, half_consensus


# ==========================================
# 5. השוואת הצורה של אותה אות לאורך המגילה
# ==========================================
def letter_shape_profiles(features, page_ids, n_pages, n_letters=30, min_per_page=5, min_pages=45):
    """
    מחלקת את האותיות ל"מילון" גס (כל קבוצה היא בערך אות אחת), ומחזירה לכל קבוצה את הצורה הממוצעת
    שלה בכל עמוד. כאן לא משתמשים בשכיחות האותיות, רק בצורה - כך שהבדלי כתיב לא משפיעים.
    """
    letter_ids = MiniBatchKMeans(n_letters, random_state=0, n_init=3, batch_size=4096).fit(features).labels_

    profiles = {}
    for k in range(n_letters):
        counts = np.bincount(page_ids[letter_ids == k], minlength=n_pages)
        enough = counts >= min_per_page
        if enough.sum() < min_pages:
            continue
        means = np.array([
            features[(letter_ids == k) & (page_ids == p)].mean(axis=0) if enough[p] else np.zeros(features.shape[1])
            for p in range(n_pages)
        ])
        means[~enough] = means[enough].mean(axis=0)  # עמוד עם מעט מדי דוגמאות מקבל את הממוצע הכללי
        profiles[k] = means
    return letter_ids, profiles


def shape_cut_scan(profiles, n_pages, min_side=6):
    """
    לכל נקודת חיתוך אפשרית לאורך המגילה: עד כמה צורת האותיות שונה בין שני הצדדים.
    1. סטטיסטי דמוי-F לכל אות (הבדל בין הממוצעים ביחס לפיזור בין העמודים).
    2. Leave-one-page-out: בכמה עמודים אפשר לנחש את הצד הנכון לפי צורת האותיות בלבד.
    """
    cuts = np.arange(min_side, n_pages - min_side + 1)
    pages = np.arange(n_pages)

    def f_stat(means, cut):
        a, b = means[:cut], means[cut:]
        within = (a.var(axis=0, ddof=1).sum() * (len(a) - 1) + b.var(axis=0, ddof=1).sum() * (len(b) - 1)) / (n_pages - 2)
        return ((a.mean(axis=0) - b.mean(axis=0)) ** 2).sum() * len(a) * len(b) / n_pages / within

    f_scores = np.array([[f_stat(means, cut) for cut in cuts] for means in profiles.values()])

    stacked = np.hstack(list(profiles.values()))
    correct = []
    for cut in cuts:
        second = pages >= cut
        hits = 0
        for p in pages:
            rest = pages != p
            z = (stacked - stacked[rest].mean(axis=0)) / (stacked[rest].std(axis=0) + 1e-9)
            closer_to_second = (np.linalg.norm(z[p] - z[rest & second].mean(axis=0))
                                < np.linalg.norm(z[p] - z[rest & ~second].mean(axis=0)))
            hits += closer_to_second == second[p]
        correct.append(hits)

    return cuts, f_scores, np.array(correct)


# ==========================================
# 6. בקרות: עובי הקו ותפרי היריעות
# ==========================================
def thin_patches(patches, line_width=3):
    """
    מדללת כל אות לשלד ברוחב פיקסל ומעבה אותו מחדש לעובי קבוע - כך שנשארת צורת האות בלי עובי הקו.
    מחזירה גם את עובי הקו המקורי של כל אות (שטח חלקי אורך השלד, ביחידות של התמונה המנורמלת).
    """
    kernel = np.ones((line_width, line_width), np.uint8)
    thinned, widths = [], []
    for patch in patches:
        ink = patch > 127
        skeleton = skeletonize(ink)
        thinned.append(cv2.dilate(skeleton.astype(np.uint8) * 255, kernel))
        widths.append(ink.sum() / max(skeleton.sum(), 1))
    return np.array(thinned), np.array(widths)


def neighbour_distances(profiles):
    """מרחק הצורה בין כל עמוד לעמוד שאחריו."""
    stacked = np.hstack(list(profiles.values()))
    z = (stacked - stacked.mean(axis=0)) / (stacked.std(axis=0) + 1e-9)
    return np.linalg.norm(z[1:] - z[:-1], axis=1)


# ==========================================
# 7. ניתוח מלא מקובץ אחד בודד
# ==========================================
def group_count_test(signatures, hist, max_groups=4, n_shuffles=1000, seed=0):
    """
    קריטריונים פנימיים למספר הקבוצות: silhouette ויציבות לכל מספר קבוצות, והשוואת ה-silhouette של
    שתי קבוצות לנתונים מעורבבים (כל צורה מעורבבת בנפרד בין העמודים).
    """
    rows = []
    for k in range(2, max_groups + 1):
        groups = cluster_pages(signatures, k)
        loo_ari, half_ari, _, _ = clustering_stability(hist, groups, k, n_random=300)
        rows.append(dict(n_groups=k, silhouette=silhouette_score(signatures, groups),
                         leave_one_out_ari=loo_ari.mean(), random_half_ari=half_ari.mean(),
                         labels=''.join(map(str, groups))))
    rng = np.random.default_rng(seed)
    null = np.empty(n_shuffles)
    for i in range(n_shuffles):
        shuffled = np.column_stack([rng.permutation(signatures[:, j]) for j in range(signatures.shape[1])])
        null[i] = silhouette_score(shuffled, cluster_pages(shuffled, 2))
    observed = rows[0]['silhouette']
    shuffle = dict(observed=observed, null_mean=null.mean(), null_max=null.max(), n_shuffles=n_shuffles,
                   n_at_least_observed=int((null >= observed).sum()),
                   p=(1 + (null >= observed).sum()) / (n_shuffles + 1))
    return pd.DataFrame(rows), shuffle, null


def save_results(results_dir, tables, arrays, summary, descriptions):
    """שומרת את כל התוצאות המספריות: טבלאות כ-CSV, מערכים כ-NPZ, סיכום כ-JSON, ו-MANIFEST שמתאר כל קובץ."""
    os.makedirs(results_dir, exist_ok=True)
    plain = lambda o: o.item() if isinstance(o, np.generic) else o.tolist() if isinstance(o, np.ndarray) else str(o)
    manifest = {}
    for name, table in tables.items():
        table.to_csv(os.path.join(results_dir, f'{name}.csv'), index=False)
        manifest[f'{name}.csv'] = dict(description=descriptions[name], rows=len(table), columns=list(table.columns))
    for name, array in arrays.items():
        np.savez_compressed(os.path.join(results_dir, f'{name}.npz'), **array)
        manifest[f'{name}.npz'] = dict(description=descriptions[name],
                                       arrays={k: list(np.shape(v)) for k, v in array.items()})
    with open(os.path.join(results_dir, 'summary.json'), 'w') as f:
        json.dump(summary, f, indent=1, default=plain)
    manifest['summary.json'] = dict(description=descriptions['summary'], keys=list(summary))
    with open(os.path.join(results_dir, 'MANIFEST.json'), 'w') as f:
        json.dump(manifest, f, indent=1, default=plain)
    print(f"התוצאות נשמרו בתיקייה '{results_dir}' ({len(manifest)} קבצים; ראה MANIFEST.json).")


def analyze_full_scroll(scroll_image_path, n_writers=2, plots_dir="plots", results_dir="column_level_output"):
    # א. חיתוך לעמודים
    column_paths = split_scroll_into_columns(scroll_image_path)

    if not column_paths:
        print("לא חולצו עמודים. אבחן את קובץ התמונה.")
        return

    # ב. חילוץ אותיות מכל העמודים
    patches, page_ids, labels = [], [], []
    for path in column_paths:
        page_patches = extract_letter_patches(path)
        if not page_patches:
            continue
        patches.extend(page_patches)
        page_ids.extend([len(labels)] * len(page_patches))
        labels.append(os.path.basename(path).split('.')[0].replace('col_', ''))

    patches = np.array(patches)
    page_ids = np.array(page_ids)
    n_pages = len(labels)
    print(f"חולצו {len(patches)} אותיות מ-{n_pages} עמודים.")

    # ג. פרופיל לכל עמוד, דמיון, וחלוקה לקבוצות
    features = compute_hog_features(patches)
    signatures, hist, shape_ids = compute_page_signatures(features, page_ids, n_pages)

    sim_matrix = np.corrcoef(signatures)
    groups = cluster_pages(signatures, n_writers)
    pc1 = PCA(1).fit_transform(signatures)[:, 0]

    for g in range(n_writers):
        print(f"קבוצה {g + 1}: עמודים {', '.join(l for l, grp in zip(labels, groups) if grp == g)}")

    # ד. מפת חום של הדמיון
    plt.figure(figsize=(12, 10))
    sns.heatmap(sim_matrix, xticklabels=labels, yticklabels=labels, cmap='RdBu_r', center=0, vmin=-0.6, vmax=0.6)
    plt.title('Similarity between scroll columns (correlation of letter-shape profiles)')
    plt.xlabel('column')
    plt.ylabel('column')
    plt.tight_layout()

    # ה. הציר הראשי (PC1) לאורך המגילה, צבוע לפי קבוצה
    plt.figure(figsize=(14, 4))
    plt.bar(range(n_pages), pc1, color=[f'C{g}' for g in groups])
    plt.axhline(0, color='gray', linewidth=0.8)
    plt.xticks(range(n_pages), labels, fontsize=7)
    plt.title('Main axis of variation (PC1) along the scroll, coloured by cluster')
    plt.xlabel('column')
    plt.ylabel('PC1')
    plt.tight_layout()

    # ו. צורות האותיות שהכי מבדילות בין שתי הקבוצות הראשונות
    in_a, in_b = groups == 0, groups == 1
    pooled = np.sqrt((hist[in_a].var(axis=0) * in_a.sum() + hist[in_b].var(axis=0) * in_b.sum()) / n_pages)
    effect = (hist[in_a].mean(axis=0) - hist[in_b].mean(axis=0)) / (pooled + 1e-9)
    top = np.argsort(-np.abs(effect))[:12]

    fig, axes = plt.subplots(2, 6, figsize=(14, 5.5))
    for ax, k in zip(axes.ravel(), top):
        ax.imshow(255 - patches[shape_ids == k].mean(axis=0), cmap='gray', vmin=0, vmax=255)
        ax.set_title(f'group 1: {100 * hist[in_a, k].mean():.1f}%\ngroup 2: {100 * hist[in_b, k].mean():.1f}%',
                     fontsize=9)
        ax.axis('off')
    fig.suptitle('Letter shapes whose frequency differs most between the two groups (mean image, % of letters)')
    plt.tight_layout()

    # ז. יציבות החלוקה כשמשמיטים צורות
    loo_ari, half_ari, loo_consensus, half_consensus = clustering_stability(hist, groups, n_writers)
    print(f"Leave-one-out: הסכמה (ARI) עם החלוקה המלאה - ממוצע {loo_ari.mean():.2f}, מינימום {loo_ari.min():.2f}; "
          f"{(loo_ari == 1).sum()} מתוך {len(loo_ari)} הרצות זהות לחלוטין.")
    print(f"חצי אקראי מהצורות: ARI ממוצע {half_ari.mean():.2f}, מינימום {half_ari.min():.2f}.")
    # לכל עמוד: באיזה שיעור מההרצות הוא נשאר עם חברי הקבוצה שלו מהחלוקה המלאה
    same_group = groups[:, None] == groups[None, :]
    for name, consensus in (('leave-one-out', loo_consensus), ('חצי אקראי', half_consensus)):
        loyalty = np.array([consensus[i, same_group[i]].mean() for i in range(n_pages)])
        unstable = [f"{l} ({v:.2f})" for l, v in zip(labels, loyalty) if v < 0.75]
        print(f"עמודים לא יציבים ({name}): {', '.join(unstable) if unstable else 'אין'}")

    fig, axes = plt.subplots(1, 2, figsize=(20, 9))
    for ax, consensus, title in zip(
            axes, (loo_consensus, half_consensus),
            ('Leave-one-shape-out', 'Random half of the shapes')):
        sns.heatmap(consensus, xticklabels=labels, yticklabels=labels, cmap='viridis', vmin=0, vmax=1, ax=ax)
        ax.set_title(f'{title}: fraction of runs in which two columns share a cluster')
        ax.tick_params(labelsize=7)
    plt.tight_layout()

    # ח. צורת אותה אות לאורך המגילה (ללא שכיחויות)
    letter_ids, profiles = letter_shape_profiles(features, page_ids, n_pages)
    stacked = np.hstack(list(profiles.values()))
    shape_signatures = (stacked - stacked.mean(axis=0)) / (stacked.std(axis=0) + 1e-9)
    shape_groups = cluster_pages(shape_signatures, n_writers)
    print("חלוקה לפי צורת האותיות בלבד:")
    for g in range(n_writers):
        print(f"  קבוצה {g + 1}: עמודים {', '.join(l for l, grp in zip(labels, shape_groups) if grp == g)}")

    cuts, f_scores, correct = shape_cut_scan(profiles, n_pages)
    best = int(np.argmax(f_scores.mean(axis=0)))
    best_cut = cuts[best]
    print(f"נקודת החיתוך החזקה ביותר לפי צורה: בין עמוד {labels[best_cut - 1]} ל-{labels[best_cut]}; "
          f"leave-one-page-out שם: {correct[best]}/{n_pages} עמודים בצד הנכון.")

    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    axes[0].plot(cuts, f_scores.mean(axis=0), marker='o', markersize=3)
    axes[0].set_ylabel('mean F-like statistic')
    axes[0].set_title('Same-letter shape difference between the two sides of every possible cut point')
    axes[1].plot(cuts, correct, marker='o', markersize=3, color='C1')
    axes[1].set_ylabel(f'pages on the correct side (of {n_pages})')
    axes[1].set_xlabel('cut after column')
    axes[1].set_title('Leave-one-page-out: side predicted from letter shape only')
    for ax in axes:
        ax.axvline(best_cut, color='gray', linestyle='--', linewidth=0.8)
    plt.tight_layout()

    # ט. האותיות שצורתן משתנה הכי הרבה בנקודת החיתוך: ממוצע לפני, ממוצע אחרי, וההפרש
    letter_keys = np.array(list(profiles.keys()))
    top_letters = letter_keys[np.argsort(-f_scores[:, best])[:8]]
    before = page_ids < best_cut
    fig, axes = plt.subplots(3, 8, figsize=(14, 6))
    for col, k in enumerate(top_letters):
        mean_a = patches[(letter_ids == k) & before].mean(axis=0)
        mean_b = patches[(letter_ids == k) & ~before].mean(axis=0)
        axes[0, col].imshow(255 - mean_a, cmap='gray', vmin=0, vmax=255)
        axes[1, col].imshow(255 - mean_b, cmap='gray', vmin=0, vmax=255)
        axes[2, col].imshow(mean_b - mean_a, cmap='RdBu_r', vmin=-60, vmax=60)
        axes[0, col].set_title(f'F={f_scores[letter_keys == k, best][0]:.1f}', fontsize=9)
    for ax in axes.ravel():
        ax.set_xticks([])
        ax.set_yticks([])
    axes[0, 0].set_ylabel(f'columns {labels[0]}-{labels[best_cut - 1]}')
    axes[1, 0].set_ylabel(f'columns {labels[best_cut]}-{labels[-1]}')
    axes[2, 0].set_ylabel('difference')
    fig.suptitle('Letters whose shape changes most at the cut (red = more ink after the cut, blue = less)')
    plt.tight_layout()

    # י. בקרת עובי הקו: אותו ניתוח על אותיות מדוללות לעובי אחיד
    thinned, widths = thin_patches(patches)
    page_width = np.array([np.median(widths[page_ids == p]) for p in range(n_pages)])
    _, thin_profiles = letter_shape_profiles(compute_hog_features(thinned), page_ids, n_pages)
    thin_cuts, thin_f, thin_correct = shape_cut_scan(thin_profiles, n_pages)
    thin_best = int(np.argmax(thin_f.mean(axis=0)))
    print(f"עובי קו חציוני: {page_width[:best_cut].mean():.2f} לפני החיתוך, {page_width[best_cut:].mean():.2f} אחריו.")
    print(f"אחרי דילול לעובי אחיד: החיתוך החזק ביותר בין עמוד {labels[thin_cuts[thin_best] - 1]} "
          f"ל-{labels[thin_cuts[thin_best]]}; leave-one-page-out שם: {thin_correct[thin_best]}/{n_pages} "
          f"(לפני הדילול: {correct[best]}/{n_pages}).")

    seams = [c - 1 for c in SHEET_FIRST_COLUMNS[1:] if c <= n_pages]  # תפר אחרי העמוד ה-c-1
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))
    axes[0].bar(range(1, n_pages + 1), page_width, color=['C0' if p < best_cut else 'C1' for p in range(n_pages)])
    axes[0].set_ylim(page_width.min() - 0.3, page_width.max() + 0.1)
    axes[0].set_ylabel('median stroke width (relative)')
    axes[0].set_title('Stroke width per column (dotted lines = sheet seams)')
    axes[1].plot(cuts, f_scores.mean(axis=0), marker='o', markersize=3, label='original letters')
    axes[1].plot(thin_cuts, thin_f.mean(axis=0), marker='o', markersize=3, label='thinned to equal stroke width')
    axes[1].set_ylabel('mean F-like statistic')
    axes[1].set_title('Same-letter shape difference at every cut point')
    axes[1].legend()
    axes[2].plot(cuts, correct, marker='o', markersize=3, label='original letters')
    axes[2].plot(thin_cuts, thin_correct, marker='o', markersize=3, label='thinned to equal stroke width')
    axes[2].set_ylabel(f'pages on the correct side (of {n_pages})')
    axes[2].set_xlabel('column / cut after column')
    axes[2].set_title('Leave-one-page-out')
    axes[2].legend()
    for ax in axes:
        ax.set_xlim(0, n_pages + 1)
        for seam in seams:
            ax.axvline(seam + 0.5 if ax is axes[0] else seam, color='gray', linestyle=':', linewidth=0.8)
    plt.tight_layout()

    # יא. בקרת תפרים: האם צורת האותיות קופצת במעבר בין יריעות, יותר מאשר בין עמודים שכנים באותה יריעה
    is_seam = np.isin(np.arange(1, n_pages), seams)
    is_break = np.arange(1, n_pages) == best_cut
    seam_tests, seam_distances = [], {}
    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    for ax, name, prof in zip(axes, ('original letters', 'thinned letters'), (profiles, thin_profiles)):
        dist = neighbour_distances(prof)
        across, within = dist[is_seam & ~is_break], dist[~is_seam]
        p_value = mannwhitneyu(across, within, alternative='greater').pvalue
        seam_distances[name.split()[0]] = dist
        seam_tests.append(dict(letters=name.split()[0], median_across_seams=np.median(across), n_across=len(across),
                               median_within_sheet=np.median(within), n_within=len(within), mann_whitney_p=p_value,
                               distance_at_cut=dist[is_break][0], rank_of_cut=int((dist > dist[is_break][0]).sum()) + 1,
                               n_pairs=len(dist)))
        print(f"מרחק צורה בין עמודים שכנים ({name}): חציון {np.median(across):.1f} על פני תפר "
              f"({len(across)} תפרים, בלי {labels[best_cut - 1]}/{labels[best_cut]}), {np.median(within):.1f} בתוך יריעה "
              f"({len(within)}); Mann-Whitney p={p_value:.2f}. בחיתוך עצמו: {dist[is_break][0]:.1f} "
              f"(מקום {int((dist > dist[is_break][0]).sum()) + 1} מתוך {len(dist)}).")
        ax.bar(range(1, n_pages), dist,
               color=['C3' if b else 'C1' if sm else 'C0' for sm, b in zip(is_seam, is_break)])
        ax.set_ylim(dist.min() * 0.9, dist.max() * 1.03)
        ax.set_ylabel('shape distance to next column')
        ax.set_title(f'{name}: neighbouring columns (orange = across a sheet seam, red = the cut, blue = same sheet)')
    axes[1].set_xticks(range(1, n_pages))
    axes[1].set_xticklabels([f'{labels[i]}|{labels[i + 1]}' for i in range(n_pages - 1)], rotation=90, fontsize=6)
    plt.tight_layout()

    # יב. שמירת כל התוצאות המספריות לקבצים
    group_counts, shuffle_test, shuffle_null = group_count_test(signatures, hist)
    loyalty = {name: np.array([consensus[i, same_group[i]].mean() for i in range(n_pages)])
               for name, consensus in (('leave_one_out', loo_consensus), ('random_half', half_consensus))}
    columns = [int(l) for l in labels]
    matrix = lambda m: pd.DataFrame(m, columns=[f'col_{l}' for l in labels]).assign(column=columns)
    tables = dict(
        columns=pd.DataFrame(dict(
            column=columns, n_letters=np.bincount(page_ids, minlength=n_pages),
            sheet=np.searchsorted(SHEET_FIRST_COLUMNS, columns, side='right'),
            pc1=pc1, frequency_group=groups + 1, shape_group=shape_groups + 1, stroke_width=page_width,
            stays_with_group_leave_one_out=loyalty['leave_one_out'], stays_with_group_random_half=loyalty['random_half'])),
        similarity_matrix=matrix(sim_matrix),
        consensus_leave_one_shape_out=matrix(loo_consensus),
        consensus_random_half=matrix(half_consensus),
        shape_frequencies=pd.DataFrame(hist, columns=[f'shape_{k:02d}' for k in range(hist.shape[1])]).assign(column=columns),
        shapes=pd.DataFrame(dict(
            shape=np.arange(hist.shape[1]), n_letters=np.bincount(shape_ids, minlength=hist.shape[1]),
            share_group_1=hist[in_a].mean(axis=0), share_group_2=hist[in_b].mean(axis=0), effect_size=effect,
            among_12_most_distinctive=np.isin(np.arange(hist.shape[1]), top))),
        stability_runs=pd.concat([
            pd.DataFrame(dict(test='leave_one_shape_out', run=np.arange(len(loo_ari)), ari=loo_ari)),
            pd.DataFrame(dict(test='random_half', run=np.arange(len(half_ari)), ari=half_ari))]),
        group_count=group_counts,
        silhouette_shuffles=pd.DataFrame(dict(shuffle=np.arange(len(shuffle_null)), silhouette=shuffle_null)),
        cut_scan=pd.DataFrame(dict(
            cut_after_column=[int(labels[c - 1]) for c in cuts],
            mean_f_original=f_scores.mean(axis=0), held_out_correct_original=correct,
            mean_f_thinned=thin_f.mean(axis=0), held_out_correct_thinned=thin_correct)),
        cut_scan_by_letter_type=pd.DataFrame(
            f_scores, columns=[f'cut_after_{labels[c - 1]}' for c in cuts]).assign(letter_type=letter_keys),
        neighbour_distances=pd.DataFrame(dict(
            pair=[f'{labels[i]}|{labels[i + 1]}' for i in range(n_pages - 1)],
            original=seam_distances['original'], thinned=seam_distances['thinned'],
            across_seam=is_seam, is_strongest_cut=is_break)),
        seam_tests=pd.DataFrame(seam_tests),
    )
    arrays = dict(mean_images=dict(
        shape_mean_images=np.array([patches[shape_ids == k].mean(axis=0) for k in range(hist.shape[1])]),
        letter_types=letter_keys,
        letter_type_mean_before_cut=np.array([patches[(letter_ids == k) & before].mean(axis=0) for k in letter_keys]),
        letter_type_mean_after_cut=np.array([patches[(letter_ids == k) & ~before].mean(axis=0) for k in letter_keys])))
    summary = dict(
        image=scroll_image_path, n_columns=n_pages, n_letters=len(patches),
        letters_per_column=dict(min=int(tables['columns']['n_letters'].min()), max=int(tables['columns']['n_letters'].max())),
        frequency_groups={f'group_{g + 1}': [int(l) for l, grp in zip(labels, groups) if grp == g] for g in range(n_writers)},
        shape_groups={f'group_{g + 1}': [int(l) for l, grp in zip(labels, shape_groups) if grp == g] for g in range(n_writers)},
        silhouette_two_groups=shuffle_test,
        stability=dict(leave_one_out_ari_mean=loo_ari.mean(), leave_one_out_ari_min=loo_ari.min(),
                       leave_one_out_identical_runs=int((loo_ari == 1).sum()), leave_one_out_runs=len(loo_ari),
                       random_half_ari_mean=half_ari.mean(), random_half_ari_min=half_ari.min(),
                       random_half_runs=len(half_ari)),
        unstable_columns={name: [int(l) for l, v in zip(labels, values) if v < 0.75] for name, values in loyalty.items()},
        shape_cut=dict(after_column=int(labels[best_cut - 1]), mean_f=f_scores.mean(axis=0)[best],
                       held_out_correct=int(correct[best]),
                       thinned_after_column=int(labels[thin_cuts[thin_best] - 1]), thinned_mean_f=thin_f.mean(axis=0)[thin_best],
                       thinned_held_out_correct=int(thin_correct[thin_best]), n_letter_types=len(profiles)),
        stroke_width=dict(before_cut=page_width[:best_cut].mean(), after_cut=page_width[best_cut:].mean()),
        sheet_first_columns=list(SHEET_FIRST_COLUMNS),
    )
    descriptions = dict(
        columns="One row per column: letters, sheet, main axis (PC1), group in the frequency clustering and in the shape-only clustering, median relative stroke width, and how often the column stays with its group when shapes are left out.",
        similarity_matrix="Correlation between the standardised shape-frequency profiles of the columns (the heatmap).",
        consensus_leave_one_shape_out="Share of leave-one-shape-out runs in which two columns fall in the same group.",
        consensus_random_half="Share of random-half-of-shapes runs in which two columns fall in the same group.",
        shape_frequencies="Share of each column's letters that belong to each of the 80 shapes.",
        shapes="One row per shape: size, mean share in each frequency group, standardised difference between the groups.",
        stability_runs="Adjusted Rand index of every stability run against the full two-group clustering.",
        group_count="Silhouette and stability for 2, 3 and 4 groups, with the group label of every column.",
        silhouette_shuffles="Silhouette of the two-group split in each shuffled data set (null distribution).",
        cut_scan="Same-letter shape, for every cut point: mean F-like statistic and held-out columns on the correct side, for original and thinned letters.",
        cut_scan_by_letter_type="F-like statistic of every letter type at every cut point (original letters).",
        neighbour_distances="Shape distance between each column and the next, original and thinned letters, with seam and cut flags.",
        seam_tests="Mann-Whitney comparison of neighbour distances across sheet seams against within sheets.",
        mean_images="Average 32x32 image of each of the 80 shapes, and of each letter type before and after the strongest cut.",
        summary="Headline numbers of the column-level analysis.",
    )
    save_results(results_dir, tables, arrays, summary, descriptions)

    # שמירת הגרפים לקבצים
    os.makedirs(plots_dir, exist_ok=True)
    for num, name in zip(plt.get_fignums(), ('similarity_heatmap', 'pc1_along_scroll', 'distinctive_shapes',
                                             'stability_consensus', 'shape_cut_scan', 'shape_before_after',
                                             'stroke_width_control', 'sheet_seam_control')):
        plt.figure(num).savefig(os.path.join(plots_dir, f'{name}.png'), dpi=150)
    print(f"הגרפים נשמרו בתיקייה '{plots_dir}'.")

    plt.show()


if __name__ == '__main__':
    fileame=os.path.join("/home/roy/FS/Dropbox/WORK/Code/Python/scrolls/","Great_Isaiah_Scroll.jpg")
    # הרצה:
    analyze_full_scroll(fileame)
