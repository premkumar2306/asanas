#!/usr/bin/env python3
"""
TESS Transit Search Using Box Least Squares (BLS)

Searches for periodic transit signals in cleaned light curves.
Generates diagnostic plots for candidate periods.

Input: data/lightcurves/{TIC_ID}_lc.fits
Output: output/bls_results.csv, diagnostic plots per candidate
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import lightkurve as lk
from astropy.timeseries import BoxLeastSquares
from astropy import units as u
import warnings
warnings.filterwarnings('ignore')


def run_bls(lc, period_min=0.5, period_max=None, frequency_factor=10):
    """
    Run Box Least Squares period search.

    Parameters:
    -----------
    lc : LightCurve
        Cleaned light curve
    period_min : float
        Minimum period to search (days)
    period_max : float
        Maximum period to search (days). If None, use 0.9 × baseline
    frequency_factor : int
        Oversampling factor for frequency grid

    Returns:
    --------
    BLS result object
    """

    # Set maximum period based on baseline
    baseline = lc.time.value[-1] - lc.time.value[0]

    if period_max is None:
        period_max = 0.9 * baseline

    print(f"    BLS search: P_min = {period_min:.2f} d, P_max = {period_max:.2f} d")
    print(f"    Baseline: {baseline:.1f} days")

    # Convert to astropy BLS format
    time = lc.time.value
    flux = lc.flux.value
    flux_err = np.full_like(flux, np.std(flux))  # Use constant uncertainty

    # Create BLS object
    bls = BoxLeastSquares(time * u.day, flux, flux_err)

    # Define period grid
    periods = np.linspace(period_min, period_max, int(frequency_factor * (period_max - period_min) * 100))

    # Run BLS
    print(f"    Running BLS over {len(periods)} periods...")
    bls_result = bls.autopower(periods * u.day, frequency_factor=frequency_factor)

    print(f"    BLS complete")

    return bls_result


def identify_peaks(bls_result, n_peaks=5):
    """
    Identify top N peaks in BLS power spectrum.

    Parameters:
    -----------
    bls_result : BLS result
        Output from BoxLeastSquares.autopower()
    n_peaks : int
        Number of peaks to return

    Returns:
    --------
    list of dicts with peak parameters
    """

    power = bls_result.power
    period = bls_result.period.value

    # Find peaks
    peaks = []

    for i in range(n_peaks):
        # Find maximum
        idx_max = np.argmax(power)
        peak_power = power[idx_max]
        peak_period = period[idx_max]

        # Get BLS model parameters at this period
        # (depth, duration, transit time)
        stats = bls_result.compute_stats(period[idx_max] * u.day)

        peaks.append({
            'period': peak_period,
            'power': peak_power,
            'depth': stats['depth'][0],
            'duration': stats['duration'][0].to(u.hour).value,
            'transit_time': stats['transit_time'][0].value,
            'snr': stats['depth_snr'][0]
        })

        # Zero out region around this peak to find next peak
        # (avoid harmonics)
        mask_width = int(0.01 * len(power))  # 1% of spectrum
        idx_start = max(0, idx_max - mask_width)
        idx_end = min(len(power), idx_max + mask_width + 1)
        power[idx_start:idx_end] = 0

    return peaks


def fold_light_curve(lc, period, transit_time):
    """
    Fold light curve at given period and epoch.

    Parameters:
    -----------
    lc : LightCurve
        Light curve object
    period : float
        Period (days)
    transit_time : float
        Transit center time (same units as lc.time)

    Returns:
    --------
    Folded LightCurve object
    """

    lc_folded = lc.fold(period=period * u.day, epoch_time=transit_time)

    return lc_folded


def plot_bls_results(lc, bls_result, peaks, tic_id, output_dir):
    """
    Generate diagnostic plots for BLS results.

    Creates:
    1. BLS periodogram
    2. Folded light curves for top 3 peaks
    3. Odd/even transit comparison (for top peak)

    Parameters:
    -----------
    lc : LightCurve
        Original light curve
    bls_result : BLS result
        BLS output
    peaks : list
        List of peak dictionaries
    tic_id : str
        TIC identifier
    output_dir : Path
        Output directory
    """

    # Create subdirectory for this target
    target_dir = output_dir / f'TIC_{tic_id}'
    target_dir.mkdir(parents=True, exist_ok=True)

    # Plot 1: BLS Periodogram
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(bls_result.period, bls_result.power, 'k-', linewidth=0.5)

    # Mark top peaks
    for i, peak in enumerate(peaks[:3]):
        ax.axvline(peak['period'], color=f'C{i}', linestyle='--', alpha=0.7,
                   label=f"Peak {i+1}: P={peak['period']:.3f} d, S/N={peak['snr']:.1f}")

    ax.set_xlabel('Period (days)', fontsize=12)
    ax.set_ylabel('BLS Power', fontsize=12)
    ax.set_title(f'TIC {tic_id} - BLS Periodogram', fontsize=14)
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(target_dir / 'bls_periodogram.png', dpi=150, bbox_inches='tight')
    plt.close()

    # Plot 2: Folded light curves (top 3 peaks)
    fig, axes = plt.subplots(3, 1, figsize=(10, 9))

    for i, (ax, peak) in enumerate(zip(axes, peaks[:3])):
        lc_folded = fold_light_curve(lc, peak['period'], peak['transit_time'])

        # Bin for clarity
        lc_binned = lc_folded.bin(time_bin_size=0.01)  # 1% of phase

        ax.plot(lc_folded.phase.value, lc_folded.flux.value, 'k.', markersize=1, alpha=0.3, label='Data')
        ax.plot(lc_binned.phase.value, lc_binned.flux.value, 'r-', linewidth=2, label='Binned')

        ax.set_ylabel('Normalized Flux', fontsize=11)
        ax.set_title(f'Peak {i+1}: P={peak["period"]:.4f} d, Depth={peak["depth"]*1e6:.0f} ppm, S/N={peak["snr"]:.1f}',
                     fontsize=11)
        ax.axhline(1.0, color='gray', linestyle='--', alpha=0.5, linewidth=1)
        ax.grid(alpha=0.3)
        ax.legend(loc='upper right')

    axes[-1].set_xlabel('Phase', fontsize=12)
    plt.suptitle(f'TIC {tic_id} - Folded Light Curves (Top 3 Periods)', fontsize=14)
    plt.tight_layout()
    plt.savefig(target_dir / 'folded_lightcurves.png', dpi=150, bbox_inches='tight')
    plt.close()

    # Plot 3: Odd/Even transit check (top peak only)
    peak_best = peaks[0]

    fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)

    # Fold at best period
    lc_folded = fold_light_curve(lc, peak_best['period'], peak_best['transit_time'])

    # Separate odd and even transits
    phase = lc_folded.phase.value
    flux = lc_folded.flux.value

    # Compute transit number
    time_from_epoch = lc.time.value - peak_best['transit_time']
    transit_number = np.round(time_from_epoch / peak_best['period'])

    # Fold again with transit numbers
    odd_mask = (transit_number % 2) != 0
    even_mask = (transit_number % 2) == 0

    # Create separate folded light curves
    phase_odd = ((lc.time.value[odd_mask] - peak_best['transit_time']) / peak_best['period']) % 1
    phase_odd[phase_odd > 0.5] -= 1  # Center at 0
    flux_odd = lc.flux.value[odd_mask]

    phase_even = ((lc.time.value[even_mask] - peak_best['transit_time']) / peak_best['period']) % 1
    phase_even[phase_even > 0.5] -= 1
    flux_even = lc.flux.value[even_mask]

    # Plot odd transits
    axes[0].plot(phase_odd, flux_odd, 'b.', markersize=1, alpha=0.5, label='Odd transits')
    axes[0].axhline(1.0, color='gray', linestyle='--', alpha=0.5)
    axes[0].set_ylabel('Normalized Flux', fontsize=11)
    axes[0].set_title('Odd Transits', fontsize=11)
    axes[0].grid(alpha=0.3)
    axes[0].set_xlim(-0.2, 0.2)

    # Plot even transits
    axes[1].plot(phase_even, flux_even, 'r.', markersize=1, alpha=0.5, label='Even transits')
    axes[1].axhline(1.0, color='gray', linestyle='--', alpha=0.5)
    axes[1].set_ylabel('Normalized Flux', fontsize=11)
    axes[1].set_xlabel('Phase', fontsize=12)
    axes[1].set_title('Even Transits', fontsize=11)
    axes[1].grid(alpha=0.3)
    axes[1].set_xlim(-0.2, 0.2)

    plt.suptitle(f'TIC {tic_id} - Odd/Even Transit Comparison (P={peak_best["period"]:.4f} d)', fontsize=14)
    plt.tight_layout()
    plt.savefig(target_dir / 'odd_even_transits.png', dpi=150, bbox_inches='tight')
    plt.close()

    print(f"    Plots saved to {target_dir}")


def search_single_target(tic_id, lc_dir, output_dir):
    """
    Run BLS search for one target.

    Parameters:
    -----------
    tic_id : str
        TIC identifier
    lc_dir : Path
        Directory containing light curves
    output_dir : Path
        Directory for output plots

    Returns:
    --------
    dict with search results, or None if failed
    """

    print(f"\nSearching TIC {tic_id}")
    print("-" * 60)

    # Load light curve
    lc_file = lc_dir / f'TIC_{tic_id}_lc.fits'

    if not lc_file.exists():
        print(f"  ERROR: Light curve not found at {lc_file}")
        return None

    try:
        lc = lk.read(lc_file)
        print(f"  Loaded light curve: {len(lc)} points")
    except Exception as e:
        print(f"  ERROR loading light curve: {e}")
        return None

    # Run BLS
    try:
        bls_result = run_bls(lc, period_min=0.5, period_max=None, frequency_factor=10)
    except Exception as e:
        print(f"  ERROR running BLS: {e}")
        return None

    # Identify peaks
    peaks = identify_peaks(bls_result, n_peaks=5)

    print(f"  Top 5 periods found:")
    for i, peak in enumerate(peaks):
        print(f"    {i+1}. P={peak['period']:.4f} d, Depth={peak['depth']*1e6:.0f} ppm, S/N={peak['snr']:.1f}")

    # Generate plots
    try:
        plot_bls_results(lc, bls_result, peaks, tic_id, output_dir)
    except Exception as e:
        print(f"  WARNING: Plotting failed: {e}")

    # Return results
    results = {
        'TIC_ID': tic_id,
        'n_points': len(lc),
        'baseline_days': lc.time.value[-1] - lc.time.value[0],
        'peaks': peaks
    }

    return results


def main():
    """Main execution flow."""

    print("=" * 60)
    print("TESS TRANSIT SEARCH (BLS)")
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

    # Set paths
    lc_dir = Path('../data/lightcurves')
    output_dir = Path('../output/bls_results')
    output_dir.mkdir(parents=True, exist_ok=True)

    # Check for light curves
    lc_files = list(lc_dir.glob('TIC_*_lc.fits'))
    print(f"Found {len(lc_files)} light curve files")

    if len(lc_files) == 0:
        print("\nERROR: No light curves found.")
        print("Run 2_data_ingestion.py first.")
        return

    # Process all targets
    print("\nStarting BLS search...")
    print("(Estimated time: 1-2 hours for 100 targets)\n")

    all_results = []

    for idx, row in targets.iterrows():
        tic_id = row['TIC_ID']

        # Progress
        print(f"\n[{idx+1}/{len(targets)}] Progress: {100*(idx+1)/len(targets):.1f}%")

        result = search_single_target(tic_id, lc_dir, output_dir)

        if result is not None:
            all_results.append(result)

    # Compile results into table
    print("\nCompiling results table...")

    rows = []
    for result in all_results:
        tic_id = result['TIC_ID']
        baseline = result['baseline_days']

        for i, peak in enumerate(result['peaks']):
            rows.append({
                'TIC_ID': tic_id,
                'peak_rank': i + 1,
                'period': peak['period'],
                'depth_ppm': peak['depth'] * 1e6,
                'duration_hours': peak['duration'],
                'transit_time': peak['transit_time'],
                'snr': peak['snr'],
                'power': peak['power'],
                'baseline_days': baseline
            })

    results_df = pd.DataFrame(rows)

    # Save to CSV
    output_csv = Path('../output/bls_results.csv')
    results_df.to_csv(output_csv, index=False)

    print("\n" + "=" * 60)
    print("BLS SEARCH COMPLETE")
    print("=" * 60)
    print(f"\nTotal targets searched: {len(all_results)}")
    print(f"Total candidate periods identified: {len(results_df)}")

    # Filter for strong candidates (S/N > 7)
    strong_candidates = results_df[results_df['snr'] > 7]
    print(f"Strong candidates (S/N > 7): {len(strong_candidates)}")

    if len(strong_candidates) > 0:
        print("\nTop 10 candidates by S/N:")
        top10 = strong_candidates.nlargest(10, 'snr')
        print(top10[['TIC_ID', 'period', 'depth_ppm', 'snr']].to_string(index=False))

    print(f"\nResults saved to: {output_csv}")
    print(f"Diagnostic plots saved to: {output_dir}")

    print("\nNext step: Run 4_vetting.py to eliminate false positives")


if __name__ == "__main__":
    main()
