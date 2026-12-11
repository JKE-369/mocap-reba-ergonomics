# Measuring Ergonomics with Motion Capture: Automated REBA Scoring

Manual ergonomic assessments are slow and subjective: an expert watches a worker and scores postures by eye. This project automates the **REBA** (Rapid Entire Body Assessment) method using motion capture. A Python pipeline reads BVH recordings of 12 typical workplace activities, computes joint angles for every frame, scores each frame with REBA, and exports the results to Blender, where the risk is shown on the animated skeleton.

Built as a group case study in Intelligent Systems in Production (M.Eng. Applied Artificial Intelligence for Digital Production Management, Deggendorf Institute of Technology, Campus Cham, summer semester 2026).

## Pipeline

```
BVH motion capture → forward kinematics → joint angles → REBA tables A/B/C → per-frame score
        → charts + Excel report → JSON export → Blender visualization of risk per frame
```

1. **BVH parsing:** reads the skeleton hierarchy and rotation channels of each recording.
2. **Forward kinematics:** computes world positions of all joints for every frame.
3. **Angle extraction:** trunk, neck, legs/knees, upper arm, lower arm and wrist angles, including trunk twist and side bending.
4. **REBA scoring:** body-part scores, REBA tables A, B and C, load from the file name (2, 5 or 10 kg), coupling and activity score.
5. **Outputs:** time series, peak and mean REBA per activity, risk level and recommended action, Excel report and a JSON file for Blender.
6. **Blender:** an add-on script overlays the REBA score and risk colour on the animation and marks the peak-risk frames.

## Results

| Activity | Load (kg) | Peak REBA | Mean REBA | Risk level |
|---|---|---|---|---|
| Normal standing | 0 | 3 | 2.2 | Low |
| Forward bend | 0 | 9 | 5.5 | High |
| Floor to waist | 2 | 10 | 6.5 | High |
| Floor to waist | 5 | 11 | 7.9 | Very High |
| Floor to waist | 10 | 12 | 8.6 | Very High |
| Waist to shoulder | 2 | 5 | 3.5 | Medium |
| Waist to shoulder | 5 | 7 | 5.4 | Medium |
| Waist to shoulder | 10 | 9 | 5.2 | High |
| Twist | 5 | 7 | 5.2 | Medium |
| Twist | 10 | 9 | 7.1 | High |
| Overhead reach | 2 | 7 | 3.9 | Medium |
| Pick and place | 2 | 12 | 9.5 | Very High |

Lifting from the floor and repetitive pick-and-place carry the highest risk; risk rises with load for every lifting task. The script also runs sanity checks that compare each activity's peak score with the expected REBA range.

![REBA time series](results/reba_timeseries.png)

![Peak REBA frame in Blender: floor to waist, 10 kg](results/peak_frames/Floor_to_Waist10kg_Peak_Reba.png)

More charts: [peak vs mean bar chart](results/reba_bar.png), [body-part heatmap](results/reba_heatmap.png), and [peak frames for all activities](results/peak_frames/).

## Run it

```bash
pip install -r requirements.txt
python src/reba_analysis.py
```

The script reads the recordings from `data/bvh/` and writes charts, `REBA_Results.xlsx` and `reba_blender_all.json` to `results/`. Set the `BVH_FOLDER` or `OUTPUT_FOLDER` environment variables to use other folders. Coupling quality and the per-activity flags (static, repeated, rapid changes) are set at the top of the script.

**Blender visualization:** open `blender/Ergonomics_Visualization.blend`, go to the Scripting workspace, load `blender/visualize_reba.py` and run it. It reads `results/reba_blender_all.json` relative to the `.blend` file.

## Project structure

```
src/reba_analysis.py        BVH parsing, angle extraction, REBA scoring, reports, JSON export
blender/visualize_reba.py   Blender overlay of REBA score and risk colour per frame
blender/Ergonomics_Visualization.blend
data/bvh/                   12 motion capture recordings
results/                    charts, Excel report, Blender JSON, peak-frame renders
```

## Limitations

- Joint angles come from a motion capture skeleton, so wrist deviation and shoulder elevation are approximations.
- Coupling quality and activity flags are set per activity by hand, not detected from the data.
- One recording per activity and one person, so results show posture risk for these recordings rather than general limits.

## Team

Joel Kuriyen Elias, Anand Sajeev, Abin Koshy Baby and Sai Priyanka Karuparthi. Supervised by Prof. Dr. Tim Weber.
