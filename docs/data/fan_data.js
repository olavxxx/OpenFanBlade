window.FAN_STUDIO_DATA = {
  "meta": {
    "title": "Noctua NF-A12x25 Multi-Fan CAD Studio",
    "methodology": "Real STL mesh measurements combined with an OEM-calibrated 1D Blade Element Momentum Theory (BEMT) model at 2000 RPM (relative estimate, not 3D CFD).",
    "rpm_ref": 2000.0,
    "oem_specs_2000": {
      "q_max_m3h": 102.1,
      "dp_max_mmh2o": 2.34,
      "power_w": 1.68,
      "noise_dba": 22.6
    },
    "resistance_presets": [
      {
        "id": "open",
        "label": "Open Case / Free Air",
        "k": 4e-05
      },
      {
        "id": "filter",
        "label": "Mesh Dust Filter",
        "k": 0.00018
      },
      {
        "id": "radiator",
        "label": "240/360 Radiator",
        "k": 0.00045
      },
      {
        "id": "dense",
        "label": "Dense Fin Stack / Heatsink",
        "k": 0.00095
      }
    ]
  },
  "fans": [
    {
      "id": "original_noctua",
      "name": "Original Noctua NF-A12x25",
      "short_name": "Original OEM",
      "is_oem": true,
      "blade_count": 9,
      "blade_label": "9",
      "architecture": "OEM Sterrox Swept Axial (Reference)",
      "clearance_mm": 0.5,
      "color": "#c97a4b",
      "glb": "models/original_noctua.glb",
      "shroud_glb": null,
      "renders": {
        "iso": "renders/original_noctua_iso.jpg",
        "side": "renders/original_noctua_side.jpg"
      },
      "print_notes": "Factory injection-molded Sterrox LCP reference (0.50 mm tip clearance).",
      "geometry": {
        "volume_cm3": 31.18,
        "mass_g": 37.41,
        "inertia_g_cm2": 420.8,
        "r_max_mm": 55.28,
        "z_min_mm": 0.0,
        "z_max_mm": 16.7,
        "height_mm": 16.7,
        "blade_area_cm2": 82.8,
        "ccw_thrust_score": 0.293,
        "radial_r_mm": [
          28.12,
          30.38,
          32.62,
          34.88,
          37.12,
          39.38,
          41.62,
          43.88,
          46.12,
          48.38,
          50.62,
          52.88
        ],
        "radial_pitch_deg": [
          37.37,
          36.86,
          35.67,
          34.71,
          32.52,
          31.29,
          29.62,
          27.42,
          25.61,
          25.89,
          24.27,
          24.44
        ],
        "radial_solidity": [
          1.259,
          1.193,
          1.087,
          1.183,
          1.129,
          1.007,
          0.996,
          1.149,
          1.004,
          1.121,
          1.008,
          1.134
        ]
      },
      "aero_2000": {
        "q_max_m3h": 102.1,
        "q_max_cfm": 60.1,
        "dp_max_mmh2o": 2.34,
        "p_elec_mid_w": 1.68,
        "rpm_capped_2000": 2000,
        "bpf_2000_hz": 300.0,
        "strut_gcd": 1,
        "est_dba_2000": 22.6,
        "pq_curve": [
          {
            "q": 0.0,
            "dp": 2.34,
            "w": 0.45
          },
          {
            "q": 3.4,
            "dp": 2.324,
            "w": 0.534
          },
          {
            "q": 6.81,
            "dp": 2.31,
            "w": 0.642
          },
          {
            "q": 10.21,
            "dp": 2.298,
            "w": 0.755
          },
          {
            "q": 13.61,
            "dp": 2.285,
            "w": 0.868
          },
          {
            "q": 17.02,
            "dp": 2.273,
            "w": 0.98
          },
          {
            "q": 20.42,
            "dp": 2.258,
            "w": 1.09
          },
          {
            "q": 23.82,
            "dp": 2.239,
            "w": 1.197
          },
          {
            "q": 27.23,
            "dp": 2.214,
            "w": 1.3
          },
          {
            "q": 30.63,
            "dp": 2.18,
            "w": 1.397
          },
          {
            "q": 34.03,
            "dp": 2.136,
            "w": 1.485
          },
          {
            "q": 37.44,
            "dp": 2.077,
            "w": 1.561
          },
          {
            "q": 40.84,
            "dp": 2.002,
            "w": 1.619
          },
          {
            "q": 44.24,
            "dp": 1.912,
            "w": 1.661
          },
          {
            "q": 47.65,
            "dp": 1.811,
            "w": 1.687
          },
          {
            "q": 51.05,
            "dp": 1.702,
            "w": 1.696
          },
          {
            "q": 54.45,
            "dp": 1.587,
            "w": 1.691
          },
          {
            "q": 57.86,
            "dp": 1.47,
            "w": 1.669
          },
          {
            "q": 61.26,
            "dp": 1.353,
            "w": 1.637
          },
          {
            "q": 64.66,
            "dp": 1.235,
            "w": 1.593
          },
          {
            "q": 68.07,
            "dp": 1.118,
            "w": 1.538
          },
          {
            "q": 71.47,
            "dp": 1.001,
            "w": 1.471
          },
          {
            "q": 74.87,
            "dp": 0.884,
            "w": 1.39
          },
          {
            "q": 78.28,
            "dp": 0.767,
            "w": 1.298
          },
          {
            "q": 81.68,
            "dp": 0.649,
            "w": 1.194
          },
          {
            "q": 85.08,
            "dp": 0.532,
            "w": 1.079
          },
          {
            "q": 88.49,
            "dp": 0.415,
            "w": 0.952
          },
          {
            "q": 91.89,
            "dp": 0.298,
            "w": 0.813
          },
          {
            "q": 95.29,
            "dp": 0.184,
            "w": 0.665
          },
          {
            "q": 98.7,
            "dp": 0.081,
            "w": 0.528
          },
          {
            "q": 102.1,
            "dp": 0.0,
            "w": 0.45
          }
        ]
      }
    },
    {
      "id": "turbo_mixedflow",
      "name": "Turbo Mixed-Flow (7+7 + Shroud)",
      "short_name": "Turbo 7+7",
      "is_oem": false,
      "blade_count": 14,
      "blade_label": "7+7",
      "architecture": "Full + Splitter Mixed-Flow Impeller + Bolt-On Shroud",
      "clearance_mm": 0.65,
      "color": "#38bdf8",
      "glb": "models/turbo_mixedflow_impeller.glb",
      "shroud_glb": "models/turbo_mixedflow_shroud.glb",
      "renders": {
        "iso": "renders/turbo_mixedflow_impeller_iso.jpg",
        "side": "renders/turbo_mixedflow_impeller_side.jpg",
        "assembly": "renders/turbo_mixedflow_impeller_assembly.jpg",
        "shroud_iso": "renders/turbo_mixedflow_shroud_iso.jpg",
        "shroud_side": "renders/turbo_mixedflow_shroud_side.jpg"
      },
      "print_notes": "Support-free flat z=0.0 mm blade bottoms; shroud uses +2.5 mm barrel lift & 1.40 mm gap for SSO2 axial motor float.",
      "geometry": {
        "volume_cm3": 46.44,
        "mass_g": 55.73,
        "inertia_g_cm2": 516.6,
        "r_max_mm": 55.4,
        "z_min_mm": 0.0,
        "z_max_mm": 39.0,
        "height_mm": 39.0,
        "blade_area_cm2": 138.9,
        "ccw_thrust_score": 0.396,
        "radial_r_mm": [
          28.12,
          30.38,
          32.62,
          34.88,
          37.12,
          39.38,
          41.62,
          43.88,
          46.12,
          48.38,
          50.62,
          52.88
        ],
        "radial_pitch_deg": [
          58.02,
          56.68,
          55.56,
          54.85,
          53.83,
          52.88,
          52.29,
          50.9,
          50.34,
          49.1,
          48.16,
          45.6
        ],
        "radial_solidity": [
          1.85,
          1.85,
          1.85,
          1.85,
          1.85,
          1.85,
          1.85,
          1.745,
          1.428,
          1.481,
          1.336,
          1.299
        ]
      },
      "aero_2000": {
        "q_max_m3h": 100.5,
        "q_max_cfm": 59.1,
        "dp_max_mmh2o": 4.41,
        "p_elec_mid_w": 2.63,
        "rpm_capped_2000": 1723,
        "bpf_2000_hz": 466.7,
        "strut_gcd": 2,
        "est_dba_2000": 26.5,
        "pq_curve": [
          {
            "q": 0.0,
            "dp": 4.41,
            "w": 0.45
          },
          {
            "q": 3.35,
            "dp": 4.398,
            "w": 0.654
          },
          {
            "q": 6.7,
            "dp": 4.384,
            "w": 0.863
          },
          {
            "q": 10.05,
            "dp": 4.374,
            "w": 1.075
          },
          {
            "q": 13.39,
            "dp": 4.37,
            "w": 1.289
          },
          {
            "q": 16.74,
            "dp": 4.367,
            "w": 1.505
          },
          {
            "q": 20.09,
            "dp": 4.357,
            "w": 1.721
          },
          {
            "q": 23.44,
            "dp": 4.333,
            "w": 1.933
          },
          {
            "q": 26.79,
            "dp": 4.282,
            "w": 2.134
          },
          {
            "q": 30.14,
            "dp": 4.193,
            "w": 2.313
          },
          {
            "q": 33.49,
            "dp": 4.059,
            "w": 2.46
          },
          {
            "q": 36.83,
            "dp": 3.878,
            "w": 2.569
          },
          {
            "q": 40.18,
            "dp": 3.661,
            "w": 2.637
          },
          {
            "q": 43.53,
            "dp": 3.429,
            "w": 2.676
          },
          {
            "q": 46.88,
            "dp": 3.197,
            "w": 2.691
          },
          {
            "q": 50.23,
            "dp": 2.965,
            "w": 2.684
          },
          {
            "q": 53.58,
            "dp": 2.733,
            "w": 2.654
          },
          {
            "q": 56.93,
            "dp": 2.504,
            "w": 2.601
          },
          {
            "q": 60.27,
            "dp": 2.285,
            "w": 2.525
          },
          {
            "q": 63.62,
            "dp": 2.07,
            "w": 2.427
          },
          {
            "q": 66.97,
            "dp": 1.856,
            "w": 2.306
          },
          {
            "q": 70.32,
            "dp": 1.641,
            "w": 2.163
          },
          {
            "q": 73.67,
            "dp": 1.426,
            "w": 1.996
          },
          {
            "q": 77.02,
            "dp": 1.212,
            "w": 1.807
          },
          {
            "q": 80.36,
            "dp": 0.998,
            "w": 1.597
          },
          {
            "q": 83.71,
            "dp": 0.792,
            "w": 1.374
          },
          {
            "q": 87.06,
            "dp": 0.596,
            "w": 1.142
          },
          {
            "q": 90.41,
            "dp": 0.412,
            "w": 0.905
          },
          {
            "q": 93.76,
            "dp": 0.243,
            "w": 0.67
          },
          {
            "q": 97.11,
            "dp": 0.101,
            "w": 0.501
          },
          {
            "q": 100.46,
            "dp": 0.0,
            "w": 0.45
          }
        ]
      }
    },
    {
      "id": "tandem_showdown",
      "name": "Tandem Showdown (6+6)",
      "short_name": "Tandem Showdown",
      "is_oem": false,
      "blade_count": 12,
      "blade_label": "6+6",
      "architecture": "Slotted Bi-Plane + 0.8 mm Tubercles (16.7 mm frame fit)",
      "clearance_mm": 0.65,
      "color": "#34d399",
      "glb": "models/tandem_showdown.glb",
      "shroud_glb": null,
      "renders": {
        "iso": "renders/showdown_iso.jpg",
        "side": "renders/showdown_side.jpg",
        "overlay": "renders/showdown_overlay.jpg"
      },
      "print_notes": "Fits cleanly inside stock 25 mm Noctua frame (Z = 0.00..16.70 mm); organic supports recommended.",
      "geometry": {
        "volume_cm3": 25.7,
        "mass_g": 30.84,
        "inertia_g_cm2": 296.8,
        "r_max_mm": 55.4,
        "z_min_mm": 0.0,
        "z_max_mm": 16.7,
        "height_mm": 16.7,
        "blade_area_cm2": 76.8,
        "ccw_thrust_score": 0.291,
        "radial_r_mm": [
          28.12,
          30.38,
          32.62,
          34.88,
          37.12,
          39.38,
          41.62,
          43.88,
          46.12,
          48.38,
          50.62,
          52.88
        ],
        "radial_pitch_deg": [
          40.38,
          39.36,
          38.05,
          37.69,
          35.75,
          34.14,
          32.37,
          31.34,
          31.11,
          28.55,
          27.86,
          26.02
        ],
        "radial_solidity": [
          1.107,
          1.013,
          0.985,
          1.205,
          1.198,
          0.853,
          0.917,
          0.905,
          1.103,
          0.943,
          1.136,
          0.91
        ]
      },
      "aero_2000": {
        "q_max_m3h": 119.5,
        "q_max_cfm": 70.4,
        "dp_max_mmh2o": 2.35,
        "p_elec_mid_w": 2.0,
        "rpm_capped_2000": 1888,
        "bpf_2000_hz": 400.0,
        "strut_gcd": 4,
        "est_dba_2000": 25.4,
        "pq_curve": [
          {
            "q": 0.0,
            "dp": 2.354,
            "w": 0.45
          },
          {
            "q": 3.98,
            "dp": 2.349,
            "w": 0.575
          },
          {
            "q": 7.97,
            "dp": 2.344,
            "w": 0.716
          },
          {
            "q": 11.95,
            "dp": 2.339,
            "w": 0.86
          },
          {
            "q": 15.94,
            "dp": 2.334,
            "w": 1.005
          },
          {
            "q": 19.92,
            "dp": 2.329,
            "w": 1.151
          },
          {
            "q": 23.91,
            "dp": 2.324,
            "w": 1.295
          },
          {
            "q": 27.89,
            "dp": 2.319,
            "w": 1.437
          },
          {
            "q": 31.87,
            "dp": 2.314,
            "w": 1.571
          },
          {
            "q": 35.86,
            "dp": 2.302,
            "w": 1.694
          },
          {
            "q": 39.84,
            "dp": 2.246,
            "w": 1.801
          },
          {
            "q": 43.83,
            "dp": 2.17,
            "w": 1.887
          },
          {
            "q": 47.81,
            "dp": 2.074,
            "w": 1.95
          },
          {
            "q": 51.8,
            "dp": 1.964,
            "w": 1.991
          },
          {
            "q": 55.78,
            "dp": 1.847,
            "w": 2.012
          },
          {
            "q": 59.76,
            "dp": 1.729,
            "w": 2.018
          },
          {
            "q": 63.75,
            "dp": 1.611,
            "w": 2.01
          },
          {
            "q": 67.73,
            "dp": 1.493,
            "w": 1.987
          },
          {
            "q": 71.72,
            "dp": 1.375,
            "w": 1.949
          },
          {
            "q": 75.7,
            "dp": 1.257,
            "w": 1.896
          },
          {
            "q": 79.69,
            "dp": 1.139,
            "w": 1.829
          },
          {
            "q": 83.67,
            "dp": 1.02,
            "w": 1.747
          },
          {
            "q": 87.65,
            "dp": 0.902,
            "w": 1.65
          },
          {
            "q": 91.64,
            "dp": 0.784,
            "w": 1.539
          },
          {
            "q": 95.62,
            "dp": 0.666,
            "w": 1.413
          },
          {
            "q": 99.61,
            "dp": 0.548,
            "w": 1.273
          },
          {
            "q": 103.59,
            "dp": 0.429,
            "w": 1.118
          },
          {
            "q": 107.58,
            "dp": 0.313,
            "w": 0.951
          },
          {
            "q": 111.56,
            "dp": 0.199,
            "w": 0.776
          },
          {
            "q": 115.54,
            "dp": 0.09,
            "w": 0.594
          },
          {
            "q": 119.53,
            "dp": 0.0,
            "w": 0.464
          }
        ]
      }
    },
    {
      "id": "tandem_spec",
      "name": "Tandem Spec (6+6 High-Pitch)",
      "short_name": "Tandem Spec",
      "is_oem": false,
      "blade_count": 12,
      "blade_label": "6+6",
      "architecture": "Slotted Bi-Plane + 1.2 mm Tubercles (High Pitch)",
      "clearance_mm": 0.65,
      "color": "#a78bfa",
      "glb": "models/tandem_spec.glb",
      "shroud_glb": null,
      "renders": {
        "iso": "renders/spec_iso.jpg",
        "side": "renders/spec_side.jpg",
        "overlay": "renders/spec_overlay.jpg"
      },
      "print_notes": "Extends 0.87 mm below hub base (17.57 mm total); wider 2.84-3.60 mm slot for higher pitch.",
      "geometry": {
        "volume_cm3": 25.7,
        "mass_g": 30.84,
        "inertia_g_cm2": 296.6,
        "r_max_mm": 55.4,
        "z_min_mm": -0.87,
        "z_max_mm": 16.7,
        "height_mm": 17.57,
        "blade_area_cm2": 78.3,
        "ccw_thrust_score": 0.2918,
        "radial_r_mm": [
          28.12,
          30.38,
          32.62,
          34.88,
          37.12,
          39.38,
          41.62,
          43.88,
          46.12,
          48.38,
          50.62,
          52.88
        ],
        "radial_pitch_deg": [
          45.19,
          43.96,
          42.26,
          41.94,
          39.67,
          37.57,
          35.57,
          34.22,
          34.14,
          31.06,
          30.19,
          28.02
        ],
        "radial_solidity": [
          1.131,
          1.0,
          0.994,
          1.223,
          1.189,
          0.879,
          0.943,
          0.934,
          1.113,
          0.991,
          1.166,
          0.943
        ]
      },
      "aero_2000": {
        "q_max_m3h": 134.3,
        "q_max_cfm": 79.0,
        "dp_max_mmh2o": 2.36,
        "p_elec_mid_w": 2.38,
        "rpm_capped_2000": 1781,
        "bpf_2000_hz": 400.0,
        "strut_gcd": 4,
        "est_dba_2000": 26.1,
        "pq_curve": [
          {
            "q": 0.0,
            "dp": 2.36,
            "w": 0.462
          },
          {
            "q": 4.48,
            "dp": 2.355,
            "w": 0.62
          },
          {
            "q": 8.95,
            "dp": 2.35,
            "w": 0.782
          },
          {
            "q": 13.43,
            "dp": 2.345,
            "w": 0.945
          },
          {
            "q": 17.9,
            "dp": 2.34,
            "w": 1.11
          },
          {
            "q": 22.38,
            "dp": 2.335,
            "w": 1.276
          },
          {
            "q": 26.86,
            "dp": 2.33,
            "w": 1.443
          },
          {
            "q": 31.33,
            "dp": 2.325,
            "w": 1.611
          },
          {
            "q": 35.81,
            "dp": 2.32,
            "w": 1.775
          },
          {
            "q": 40.28,
            "dp": 2.315,
            "w": 1.931
          },
          {
            "q": 44.76,
            "dp": 2.31,
            "w": 2.074
          },
          {
            "q": 49.24,
            "dp": 2.309,
            "w": 2.196
          },
          {
            "q": 53.71,
            "dp": 2.232,
            "w": 2.291
          },
          {
            "q": 58.19,
            "dp": 2.133,
            "w": 2.357
          },
          {
            "q": 62.67,
            "dp": 2.016,
            "w": 2.392
          },
          {
            "q": 67.14,
            "dp": 1.89,
            "w": 2.402
          },
          {
            "q": 71.62,
            "dp": 1.762,
            "w": 2.392
          },
          {
            "q": 76.09,
            "dp": 1.633,
            "w": 2.364
          },
          {
            "q": 80.57,
            "dp": 1.505,
            "w": 2.318
          },
          {
            "q": 85.05,
            "dp": 1.376,
            "w": 2.254
          },
          {
            "q": 89.52,
            "dp": 1.248,
            "w": 2.172
          },
          {
            "q": 94.0,
            "dp": 1.119,
            "w": 2.072
          },
          {
            "q": 98.47,
            "dp": 0.991,
            "w": 1.955
          },
          {
            "q": 102.95,
            "dp": 0.862,
            "w": 1.819
          },
          {
            "q": 107.43,
            "dp": 0.733,
            "w": 1.666
          },
          {
            "q": 111.9,
            "dp": 0.604,
            "w": 1.495
          },
          {
            "q": 116.38,
            "dp": 0.476,
            "w": 1.306
          },
          {
            "q": 120.85,
            "dp": 0.347,
            "w": 1.1
          },
          {
            "q": 125.33,
            "dp": 0.218,
            "w": 0.875
          },
          {
            "q": 129.81,
            "dp": 0.096,
            "w": 0.648
          },
          {
            "q": 134.28,
            "dp": 0.0,
            "w": 0.477
          }
        ]
      }
    },
    {
      "id": "static_pressure",
      "name": "Static Pressure (7-Blade Scimitar)",
      "short_name": "Static Pressure",
      "is_oem": false,
      "blade_count": 7,
      "blade_label": "7",
      "architecture": "Wide-Chord (22.5-29 mm) 8% Camber Radiator Rotor",
      "clearance_mm": 0.65,
      "color": "#fbbf24",
      "glb": "models/static_pressure.glb",
      "shroud_glb": null,
      "renders": {
        "iso": "renders/static_pressure_iso.jpg",
        "side": "renders/static_pressure_side.jpg",
        "overlay": "renders/static_pressure_overlay.jpg"
      },
      "print_notes": "Flush 16.70 mm height; 7 blades avoid common factors with 4 frame struts.",
      "geometry": {
        "volume_cm3": 26.04,
        "mass_g": 31.25,
        "inertia_g_cm2": 307.5,
        "r_max_mm": 55.4,
        "z_min_mm": 0.0,
        "z_max_mm": 16.7,
        "height_mm": 16.7,
        "blade_area_cm2": 63.8,
        "ccw_thrust_score": 0.3006,
        "radial_r_mm": [
          28.12,
          30.38,
          32.62,
          34.88,
          37.12,
          39.38,
          41.62,
          43.88,
          46.12,
          48.38,
          50.62,
          52.88
        ],
        "radial_pitch_deg": [
          42.84,
          41.56,
          39.68,
          38.42,
          37.15,
          35.32,
          34.09,
          32.87,
          31.28,
          29.5,
          28.86,
          26.69
        ],
        "radial_solidity": [
          0.75,
          1.019,
          0.972,
          0.63,
          0.881,
          0.861,
          0.612,
          0.872,
          0.91,
          0.676,
          0.952,
          0.99
        ]
      },
      "aero_2000": {
        "q_max_m3h": 132.4,
        "q_max_cfm": 77.9,
        "dp_max_mmh2o": 2.04,
        "p_elec_mid_w": 2.06,
        "rpm_capped_2000": 1869,
        "bpf_2000_hz": 233.3,
        "strut_gcd": 1,
        "est_dba_2000": 23.4,
        "pq_curve": [
          {
            "q": 0.0,
            "dp": 2.038,
            "w": 0.45
          },
          {
            "q": 4.41,
            "dp": 2.033,
            "w": 0.555
          },
          {
            "q": 8.83,
            "dp": 2.028,
            "w": 0.693
          },
          {
            "q": 13.24,
            "dp": 2.023,
            "w": 0.832
          },
          {
            "q": 17.65,
            "dp": 2.018,
            "w": 0.972
          },
          {
            "q": 22.07,
            "dp": 2.013,
            "w": 1.112
          },
          {
            "q": 26.48,
            "dp": 2.008,
            "w": 1.255
          },
          {
            "q": 30.89,
            "dp": 2.003,
            "w": 1.397
          },
          {
            "q": 35.31,
            "dp": 1.998,
            "w": 1.538
          },
          {
            "q": 39.72,
            "dp": 1.993,
            "w": 1.672
          },
          {
            "q": 44.13,
            "dp": 1.988,
            "w": 1.796
          },
          {
            "q": 48.54,
            "dp": 1.987,
            "w": 1.902
          },
          {
            "q": 52.96,
            "dp": 1.923,
            "w": 1.985
          },
          {
            "q": 57.37,
            "dp": 1.838,
            "w": 2.041
          },
          {
            "q": 61.78,
            "dp": 1.737,
            "w": 2.07
          },
          {
            "q": 66.2,
            "dp": 1.628,
            "w": 2.079
          },
          {
            "q": 70.61,
            "dp": 1.518,
            "w": 2.071
          },
          {
            "q": 75.02,
            "dp": 1.408,
            "w": 2.047
          },
          {
            "q": 79.44,
            "dp": 1.297,
            "w": 2.009
          },
          {
            "q": 83.85,
            "dp": 1.187,
            "w": 1.955
          },
          {
            "q": 88.26,
            "dp": 1.077,
            "w": 1.886
          },
          {
            "q": 92.68,
            "dp": 0.966,
            "w": 1.802
          },
          {
            "q": 97.09,
            "dp": 0.856,
            "w": 1.703
          },
          {
            "q": 101.5,
            "dp": 0.745,
            "w": 1.588
          },
          {
            "q": 105.92,
            "dp": 0.635,
            "w": 1.458
          },
          {
            "q": 110.33,
            "dp": 0.524,
            "w": 1.313
          },
          {
            "q": 114.74,
            "dp": 0.414,
            "w": 1.152
          },
          {
            "q": 119.16,
            "dp": 0.303,
            "w": 0.977
          },
          {
            "q": 123.57,
            "dp": 0.193,
            "w": 0.787
          },
          {
            "q": 127.98,
            "dp": 0.088,
            "w": 0.591
          },
          {
            "q": 132.4,
            "dp": 0.0,
            "w": 0.46
          }
        ]
      }
    },
    {
      "id": "ring_shrouded",
      "name": "Ring Shrouded (9-Blade Tip Ring)",
      "short_name": "Ring Shrouded",
      "is_oem": false,
      "blade_count": 9,
      "blade_label": "9 + Ring",
      "architecture": "Swept Axial + Integral Rotating Tip Ring",
      "clearance_mm": 0.65,
      "color": "#f472b6",
      "glb": "models/ring_shrouded.glb",
      "shroud_glb": null,
      "renders": {
        "iso": "renders/ring_shrouded_iso.jpg",
        "side": "renders/ring_shrouded_side.jpg"
      },
      "print_notes": "Highest rotational inertia (outer tip ring) \u2014 gentler spin-up, suppresses tip-vortex hiss.",
      "geometry": {
        "volume_cm3": 27.38,
        "mass_g": 32.86,
        "inertia_g_cm2": 406.4,
        "r_max_mm": 55.4,
        "z_min_mm": 0.0,
        "z_max_mm": 16.7,
        "height_mm": 16.7,
        "blade_area_cm2": 45.4,
        "ccw_thrust_score": 0.3399,
        "radial_r_mm": [
          28.12,
          30.38,
          32.62,
          34.88,
          37.12,
          39.38,
          41.62,
          43.88,
          46.12,
          48.38,
          50.62,
          52.88
        ],
        "radial_pitch_deg": [
          37.2,
          35.94,
          34.83,
          32.65,
          31.64,
          30.51,
          29.06,
          27.76,
          26.37,
          25.1,
          24.16,
          22.21
        ],
        "radial_solidity": [
          0.671,
          0.644,
          0.871,
          0.838,
          0.574,
          0.554,
          0.755,
          0.604,
          0.677,
          0.525,
          0.692,
          0.485
        ]
      },
      "aero_2000": {
        "q_max_m3h": 87.0,
        "q_max_cfm": 51.2,
        "dp_max_mmh2o": 1.84,
        "p_elec_mid_w": 1.29,
        "rpm_capped_2000": 2000,
        "bpf_2000_hz": 300.0,
        "strut_gcd": 1,
        "est_dba_2000": 20.4,
        "pq_curve": [
          {
            "q": 0.0,
            "dp": 1.841,
            "w": 0.497
          },
          {
            "q": 2.9,
            "dp": 1.831,
            "w": 0.572
          },
          {
            "q": 5.8,
            "dp": 1.822,
            "w": 0.646
          },
          {
            "q": 8.7,
            "dp": 1.813,
            "w": 0.72
          },
          {
            "q": 11.6,
            "dp": 1.804,
            "w": 0.793
          },
          {
            "q": 14.5,
            "dp": 1.794,
            "w": 0.866
          },
          {
            "q": 17.4,
            "dp": 1.78,
            "w": 0.937
          },
          {
            "q": 20.31,
            "dp": 1.761,
            "w": 1.005
          },
          {
            "q": 23.21,
            "dp": 1.737,
            "w": 1.07
          },
          {
            "q": 26.11,
            "dp": 1.706,
            "w": 1.131
          },
          {
            "q": 29.01,
            "dp": 1.663,
            "w": 1.184
          },
          {
            "q": 31.91,
            "dp": 1.608,
            "w": 1.227
          },
          {
            "q": 34.81,
            "dp": 1.544,
            "w": 1.262
          },
          {
            "q": 37.71,
            "dp": 1.471,
            "w": 1.287
          },
          {
            "q": 40.61,
            "dp": 1.388,
            "w": 1.301
          },
          {
            "q": 43.51,
            "dp": 1.3,
            "w": 1.303
          },
          {
            "q": 46.41,
            "dp": 1.212,
            "w": 1.298
          },
          {
            "q": 49.31,
            "dp": 1.123,
            "w": 1.286
          },
          {
            "q": 52.21,
            "dp": 1.034,
            "w": 1.268
          },
          {
            "q": 55.11,
            "dp": 0.945,
            "w": 1.24
          },
          {
            "q": 58.02,
            "dp": 0.856,
            "w": 1.205
          },
          {
            "q": 60.92,
            "dp": 0.767,
            "w": 1.163
          },
          {
            "q": 63.82,
            "dp": 0.678,
            "w": 1.114
          },
          {
            "q": 66.72,
            "dp": 0.589,
            "w": 1.057
          },
          {
            "q": 69.62,
            "dp": 0.5,
            "w": 0.992
          },
          {
            "q": 72.52,
            "dp": 0.411,
            "w": 0.919
          },
          {
            "q": 75.42,
            "dp": 0.322,
            "w": 0.84
          },
          {
            "q": 78.32,
            "dp": 0.233,
            "w": 0.754
          },
          {
            "q": 81.22,
            "dp": 0.145,
            "w": 0.661
          },
          {
            "q": 84.12,
            "dp": 0.063,
            "w": 0.567
          },
          {
            "q": 87.02,
            "dp": 0.0,
            "w": 0.493
          }
        ]
      }
    }
  ]
};
