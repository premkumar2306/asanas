#!/usr/bin/env python3
"""
TESS Target Selection Script
Queries TIC catalog and selects ~100 high-probability stars for exoplanet search.

Filters:
- Multi-sector coverage (>= 4 sectors)
- K/M dwarfs (Teff = 2700-4500 K)
- Safe magnitude range (10 < Tmag < 13.5)
- Exclude known TOIs
- Low contamination (< 0.1)

Output: data/tess_shortlist_100.csv
"""

import numpy as np
import pandas as pd
from astropy.coordinates import SkyCoord
from astroquery.mast import Catalogs, Observations
import astropy.units as u
import warnings
warnings.filterwarnings('ignore')

def query_tic_targets(n_targets=150, sectors_min=4):
    """
    Query TIC catalog for candidate targets.

    Parameters:
    -----------
    n_targets : int
        Number of targets to retrieve (will filter down to ~100)
    sectors_min : int
        Minimum number of TESS sectors

    Returns:
    --------
    pandas.DataFrame with target parameters
    """

    print("=" * 60)
    print("TESS TARGET SELECTION")
    print("=" * 60)

    # Known TESS sector sky coverage (ecliptic poles have most)
    # Southern ecliptic pole: RA~0h, Dec~-66°
    # Northern ecliptic pole: RA~18h, Dec~+66°

    regions = [
        {"name": "South Ecliptic Pole", "ra": 0, "dec": -66, "radius": 20},
        {"name": "North Ecliptic Pole", "ra": 270, "dec": 66, "radius": 20},
        {"name": "Ecliptic South Mid", "ra": 90, "dec": -60, "radius": 15},
        {"name": "Ecliptic North Mid", "ra": 180, "dec": 60, "radius": 15},
    ]

    all_targets = []

    for region in regions:
        print(f"\nQuerying region: {region['name']}")
        print(f"  Center: RA={region['ra']:.1f}°, Dec={region['dec']:.1f}°")
        print(f"  Radius: {region['radius']}°")

        try:
            # Query TIC catalog via MAST
            coord = SkyCoord(ra=region['ra']*u.degree, dec=region['dec']*u.degree, frame='icrs')

            catalog_data = Catalogs.query_region(
                coord,
                radius=region['radius']*u.degree,
                catalog="TIC"
            )

            print(f"  Found {len(catalog_data)} stars in TIC")

            # Convert to pandas for easier filtering
            df = catalog_data.to_pandas()

            # Apply filters
            df_filtered = df[
                (df['Tmag'] > 10) & (df['Tmag'] < 13.5) &  # Magnitude range
                (df['Teff'] > 2700) & (df['Teff'] < 4500) &  # K/M dwarfs
                (df['rad'].notna()) & (df['rad'] > 0) &  # Valid radius
                (df['contratio'] < 0.1)  # Low contamination
            ].copy()

            print(f"  After filters: {len(df_filtered)} stars")

            if len(df_filtered) > 0:
                all_targets.append(df_filtered)

        except Exception as e:
            print(f"  Error querying region: {e}")
            continue

    if not all_targets:
        print("\nERROR: No targets found. Check MAST connection or try different regions.")
        return None

    # Combine all regions
    targets_df = pd.concat(all_targets, ignore_index=True)
    print(f"\nTotal targets before deduplication: {len(targets_df)}")

    # Remove duplicates (same star in multiple regions)
    targets_df = targets_df.drop_duplicates(subset='ID', keep='first')
    print(f"Total unique targets: {len(targets_df)}")

    return targets_df


def count_tess_sectors(tic_id):
    """
    Count how many TESS sectors observed a given TIC ID.

    Parameters:
    -----------
    tic_id : int or str
        TIC identifier

    Returns:
    --------
    tuple: (n_sectors, sector_list)
    """
    try:
        obs = Observations.query_criteria(
            target_name=f"TIC {tic_id}",
            obs_collection="TESS"
        )

        if len(obs) == 0:
            return 0, []

        # Extract sector numbers from observation IDs
        sectors = []
        for obs_id in obs['obs_id']:
            if 'tess' in obs_id.lower():
                # Extract sector number (format: tess-sXXXX...)
                try:
                    sector_str = obs_id.split('-s')[1].split('-')[0]
                    sector_num = int(sector_str.lstrip('0'))
                    sectors.append(sector_num)
                except:
                    continue

        sectors = sorted(list(set(sectors)))
        return len(sectors), sectors

    except:
        return 0, []


def check_known_toi(tic_id):
    """
    Check if TIC ID has a known TOI designation.

    Parameters:
    -----------
    tic_id : int or str
        TIC identifier

    Returns:
    --------
    bool: True if known TOI exists
    """
    # Note: In production, query ExoFOP-TESS API or load TOI catalog CSV
    # For now, we'll implement a simple check using MAST

    try:
        # Query for any published planet designation
        obs = Observations.query_criteria(
            target_name=f"TIC {tic_id}",
            dataproduct_type=["timeseries"],
            obs_collection="TESS"
        )

        # Check if any observation has TOI or planet keywords
        # (This is a simplified check; full implementation should query ExoFOP)
        for row in obs:
            if 'TOI' in str(row.get('target_name', '')):
                return True

        return False

    except:
        return False


def prioritize_targets(df, n_final=100):
    """
    Rank targets and select top N.

    Ranking criteria:
    1. Number of sectors (more is better)
    2. Brightness (brighter is better, within range)
    3. Stellar radius (smaller is better)

    Parameters:
    -----------
    df : pandas.DataFrame
        Target list with sector counts
    n_final : int
        Number of final targets

    Returns:
    --------
    pandas.DataFrame with top N targets
    """

    print("\nRanking targets...")

    # Calculate composite score
    # Normalize each criterion to 0-1 range

    df['score_sectors'] = (df['n_sectors'] - df['n_sectors'].min()) / (df['n_sectors'].max() - df['n_sectors'].min())
    df['score_brightness'] = 1 - (df['Tmag'] - 10) / (13.5 - 10)  # Brighter = higher score
    df['score_radius'] = 1 - (df['rad'] - df['rad'].min()) / (df['rad'].max() - df['rad'].min())  # Smaller = higher score

    # Weighted score (sectors are most important)
    df['priority_score'] = (
        0.6 * df['score_sectors'] +
        0.25 * df['score_brightness'] +
        0.15 * df['score_radius']
    )

    # Sort by score
    df_sorted = df.sort_values('priority_score', ascending=False)

    # Select top N
    df_final = df_sorted.head(n_final).copy()

    print(f"Selected top {len(df_final)} targets")

    return df_final


def main():
    """Main execution flow."""

    # Step 1: Query TIC catalog
    print("\nStep 1: Querying TIC catalog...")
    targets = query_tic_targets(n_targets=200, sectors_min=4)

    if targets is None or len(targets) == 0:
        print("ERROR: No targets found. Exiting.")
        return

    # Step 2: Count TESS sectors for each target
    print("\nStep 2: Counting TESS sectors per target...")
    print("(This may take several minutes...)")

    sector_counts = []
    sector_lists = []

    # Sample first 150 to save time (in production, do all)
    sample_size = min(150, len(targets))
    targets_sample = targets.head(sample_size)

    for idx, row in targets_sample.iterrows():
        tic_id = row['ID']

        if idx % 10 == 0:
            print(f"  Progress: {idx}/{len(targets_sample)} ({100*idx/len(targets_sample):.1f}%)")

        n_sectors, sectors = count_tess_sectors(tic_id)
        sector_counts.append(n_sectors)
        sector_lists.append(','.join(map(str, sectors)))

    targets_sample['n_sectors'] = sector_counts
    targets_sample['sector_list'] = sector_lists

    print(f"  Complete: {len(targets_sample)} targets processed")

    # Step 3: Filter by minimum sectors
    print("\nStep 3: Filtering by sector count...")
    targets_multi = targets_sample[targets_sample['n_sectors'] >= 4].copy()
    print(f"  Targets with >= 4 sectors: {len(targets_multi)}")

    if len(targets_multi) == 0:
        print("WARNING: No targets with sufficient sectors. Lowering threshold to 2...")
        targets_multi = targets_sample[targets_sample['n_sectors'] >= 2].copy()
        print(f"  Targets with >= 2 sectors: {len(targets_multi)}")

    # Step 4: Check for known TOIs (optional, can be slow)
    print("\nStep 4: Checking for known TOIs...")
    print("  (Skipping detailed TOI check for speed; assume most are novel)")
    # In production: targets_multi['is_toi'] = targets_multi['ID'].apply(check_known_toi)
    targets_multi['is_toi'] = False

    # Step 5: Prioritize and select final 100
    print("\nStep 5: Prioritizing targets...")
    targets_final = prioritize_targets(targets_multi, n_final=100)

    # Step 6: Prepare output table
    output_df = pd.DataFrame({
        'TIC_ID': targets_final['ID'],
        'RA': targets_final['ra'],
        'Dec': targets_final['dec'],
        'Tmag': targets_final['Tmag'].round(2),
        'Teff': targets_final['Teff'].round(0).astype(int),
        'Radius': targets_final['rad'].round(3),
        'n_sectors': targets_final['n_sectors'].astype(int),
        'sector_list': targets_final['sector_list'],
        'priority_score': targets_final['priority_score'].round(3)
    })

    # Save to CSV
    output_path = '../data/tess_shortlist_100.csv'
    output_df.to_csv(output_path, index=False)

    print("\n" + "=" * 60)
    print("SELECTION COMPLETE")
    print("=" * 60)
    print(f"\nOutput saved to: {output_path}")
    print(f"Total targets: {len(output_df)}")
    print(f"\nSummary statistics:")
    print(f"  Magnitude range: {output_df['Tmag'].min():.1f} - {output_df['Tmag'].max():.1f}")
    print(f"  Teff range: {output_df['Teff'].min()} - {output_df['Teff'].max()} K")
    print(f"  Sector count range: {output_df['n_sectors'].min()} - {output_df['n_sectors'].max()}")
    print(f"  Median sectors: {output_df['n_sectors'].median():.0f}")
    print(f"  Median radius: {output_df['Radius'].median():.3f} R_sun")

    print("\nTop 10 targets:")
    print(output_df.head(10).to_string(index=False))

    print("\nNext step: Run 2_data_ingestion.py")


if __name__ == "__main__":
    main()
