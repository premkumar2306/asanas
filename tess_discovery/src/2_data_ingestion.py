#!/usr/bin/env python3
"""
TESS Data Ingestion and Preprocessing
Downloads light curves, stitches sectors, cleans and normalizes data.

Input: data/tess_shortlist_100.csv
Output: data/lightcurves/{TIC_ID}_lc.fits (cleaned light curves)
"""

import numpy as np
import pandas as pd
import lightkurve as lk
import matplotlib.pyplot as plt
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')


def download_light_curves(tic_id, author='SPOC'):
    """
    Download all available TESS light curves for a target.

    Parameters:
    -----------
    tic_id : int or str
        TIC identifier
    author : str
        Pipeline author ('SPOC' = official 2-min cadence, 'QLP' = MIT quick-look)

    Returns:
    --------
    LightCurveCollection or None
    """

    try:
        print(f"  Searching for TIC {tic_id}...")

        # Search for TESS data
        search_result = lk.search_lightcurve(
            f"TIC {tic_id}",
            mission='TESS',
            author=author
        )

        if len(search_result) == 0:
            print(f"    WARNING: No {author} light curves found")
            # Try alternative pipeline
            if author == 'SPOC':
                print(f"    Trying QLP pipeline...")
                search_result = lk.search_lightcurve(f"TIC {tic_id}", mission='TESS', author='QLP')

            if len(search_result) == 0:
                print(f"    ERROR: No data available")
                return None

        print(f"    Found {len(search_result)} sectors")

        # Download all
        lc_collection = search_result.download_all()

        return lc_collection

    except Exception as e:
        print(f"    ERROR downloading: {e}")
        return None


def stitch_sectors(lc_collection):
    """
    Combine multiple sectors into single light curve.

    Handles:
    - Time offset normalization
    - Flux normalization per sector
    - Gap handling

    Parameters:
    -----------
    lc_collection : LightCurveCollection
        Collection of sector light curves

    Returns:
    --------
    LightCurve object
    """

    if lc_collection is None or len(lc_collection) == 0:
        return None

    try:
        # Stitch using lightkurve (handles normalization)
        lc_stitched = lc_collection.stitch()

        return lc_stitched

    except Exception as e:
        print(f"    ERROR stitching: {e}")
        return None


def clean_light_curve(lc, sigma=5, window_length=0.5):
    """
    Clean and preprocess light curve.

    Steps:
    1. Remove NaN values
    2. Sigma-clip outliers (cosmic rays, etc.)
    3. Normalize flux to median = 1.0
    4. Detrend long-term variability

    Parameters:
    -----------
    lc : LightCurve
        Raw light curve
    sigma : float
        Sigma threshold for outlier clipping
    window_length : float
        Detrending window in days (default 0.5 day = 12 hours)

    Returns:
    --------
    LightCurve object (cleaned)
    """

    if lc is None:
        return None

    try:
        # Step 1: Remove NaN
        lc = lc.remove_nans()

        if len(lc) == 0:
            print("    WARNING: No valid data after removing NaNs")
            return None

        # Step 2: Sigma clipping (removes outliers)
        lc = lc.remove_outliers(sigma=sigma)

        # Step 3: Normalize flux
        lc = lc.normalize()

        # Step 4: Detrend (remove stellar variability, preserve transits)
        # Use Savitzky-Golay filter or median filter
        # Window length must be longer than transit duration (~hours) but shorter than rotation (~days)

        # Convert window_length to data points
        cadence = np.median(np.diff(lc.time.value))  # Cadence in days
        window_points = int(window_length / cadence)

        # Ensure odd number for Savitzky-Golay
        if window_points % 2 == 0:
            window_points += 1

        # Ensure window is not larger than data
        window_points = min(window_points, len(lc) // 2)

        if window_points < 5:
            print("    WARNING: Window too small for detrending, skipping")
        else:
            lc_flatten = lc.flatten(window_length=window_points, method='savgol')
            lc = lc_flatten

        print(f"    Cleaned: {len(lc)} points, median cadence = {cadence*24*60:.1f} min")

        return lc

    except Exception as e:
        print(f"    ERROR cleaning: {e}")
        return None


def plot_light_curve(lc, tic_id, output_dir):
    """
    Generate diagnostic plot of cleaned light curve.

    Parameters:
    -----------
    lc : LightCurve
        Cleaned light curve
    tic_id : str
        TIC identifier
    output_dir : Path
        Directory to save plot
    """

    try:
        fig, ax = plt.subplots(figsize=(14, 4))

        ax.plot(lc.time.value, lc.flux.value, 'k.', markersize=1, alpha=0.5)
        ax.set_xlabel('Time (BJD - 2457000)', fontsize=12)
        ax.set_ylabel('Normalized Flux', fontsize=12)
        ax.set_title(f'TIC {tic_id} - Full Light Curve ({len(lc)} points)', fontsize=14)
        ax.grid(alpha=0.3)

        # Add horizontal line at 1.0
        ax.axhline(1.0, color='red', linestyle='--', alpha=0.5, linewidth=1)

        plt.tight_layout()
        plt.savefig(output_dir / f'TIC_{tic_id}_full_lc.png', dpi=150, bbox_inches='tight')
        plt.close()

    except Exception as e:
        print(f"    WARNING: Could not generate plot: {e}")


def process_single_target(tic_id, output_lc_dir, output_plot_dir):
    """
    Complete workflow for one target.

    Parameters:
    -----------
    tic_id : int or str
        TIC identifier
    output_lc_dir : Path
        Directory to save light curve
    output_plot_dir : Path
        Directory to save plots

    Returns:
    --------
    bool: Success status
    """

    print(f"\nProcessing TIC {tic_id}")
    print("-" * 60)

    # Download
    lc_collection = download_light_curves(tic_id, author='SPOC')

    if lc_collection is None:
        print(f"  SKIPPED: No data available")
        return False

    # Stitch
    print(f"  Stitching {len(lc_collection)} sectors...")
    lc = stitch_sectors(lc_collection)

    if lc is None:
        print(f"  SKIPPED: Stitching failed")
        return False

    # Clean
    print(f"  Cleaning light curve...")
    lc_clean = clean_light_curve(lc, sigma=5, window_length=0.5)

    if lc_clean is None:
        print(f"  SKIPPED: Cleaning failed")
        return False

    # Save
    output_file = output_lc_dir / f'TIC_{tic_id}_lc.fits'
    lc_clean.to_fits(output_file, overwrite=True)
    print(f"  Saved: {output_file}")

    # Plot
    plot_light_curve(lc_clean, tic_id, output_plot_dir)
    print(f"  Plot saved")

    print(f"  SUCCESS")
    return True


def main():
    """Main execution flow."""

    print("=" * 60)
    print("TESS DATA INGESTION")
    print("=" * 60)

    # Load target list
    shortlist_path = '../data/tess_shortlist_100.csv'

    try:
        targets = pd.read_csv(shortlist_path)
        print(f"\nLoaded {len(targets)} targets from {shortlist_path}")
    except FileNotFoundError:
        print(f"\nERROR: {shortlist_path} not found.")
        print("Run 1_target_selection.py first.")
        return

    # Create output directories
    output_lc_dir = Path('../data/lightcurves')
    output_plot_dir = Path('../output/lightcurve_plots')
    output_lc_dir.mkdir(parents=True, exist_ok=True)
    output_plot_dir.mkdir(parents=True, exist_ok=True)

    print(f"Output directories created:")
    print(f"  Light curves: {output_lc_dir}")
    print(f"  Plots: {output_plot_dir}")

    # Process all targets
    print("\nStarting data download and processing...")
    print("(This will take 1-3 hours for 100 targets)\n")

    success_count = 0
    fail_count = 0

    for idx, row in targets.iterrows():
        tic_id = row['TIC_ID']

        # Progress indicator
        print(f"\n[{idx+1}/{len(targets)}] Progress: {100*(idx+1)/len(targets):.1f}%")

        success = process_single_target(tic_id, output_lc_dir, output_plot_dir)

        if success:
            success_count += 1
        else:
            fail_count += 1

        # Checkpoint every 10 targets
        if (idx + 1) % 10 == 0:
            print("\n" + "=" * 60)
            print(f"CHECKPOINT: {idx+1}/{len(targets)} complete")
            print(f"  Success: {success_count}")
            print(f"  Failed: {fail_count}")
            print("=" * 60)

    # Final summary
    print("\n" + "=" * 60)
    print("INGESTION COMPLETE")
    print("=" * 60)
    print(f"\nTotal targets processed: {len(targets)}")
    print(f"  Success: {success_count}")
    print(f"  Failed: {fail_count}")
    print(f"  Success rate: {100*success_count/len(targets):.1f}%")

    print(f"\nOutput saved to:")
    print(f"  {output_lc_dir}")
    print(f"  {output_plot_dir}")

    print("\nNext step: Run 3_transit_search.py")


if __name__ == "__main__":
    main()
