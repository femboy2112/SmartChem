use crate::record::{Channel, Record, Sample, COLUMNS, ROWS};
use gibson_world_desktop::gibson::raster::{Rgba, RgbaRaster};
use std::ops::Range;

const COLD: Rgba = [35, 101, 179, 255];
const HOT: Rgba = [236, 142, 58, 255];
const NEUTRAL: Rgba = [120, 132, 155, 255];
const BACKGROUND: Rgba = [24, 30, 42, 255];

pub fn temperature_range(record: &Record) -> (f64, f64) {
    record
        .frames
        .iter()
        .flat_map(|frame| frame.temperature_k)
        .fold((f64::INFINITY, f64::NEG_INFINITY), |(low, high), kelvin| {
            (low.min(kelvin), high.max(kelvin))
        })
}

pub fn temperature_grid(sample: &Sample, (low, high): (f64, f64)) -> RgbaRaster {
    const TILE: u16 = 60;
    let mut raster = RgbaRaster::new(COLUMNS as u16 * TILE, ROWS as u16 * TILE);
    raster.pixels_mut().fill(BACKGROUND);
    for (cell, kelvin) in sample.temperature_k.iter().enumerate() {
        let fraction = (*kelvin - low) / (high - low).max(f64::EPSILON);
        let color = std::array::from_fn(|i| {
            (f64::from(COLD[i]) * (1.0 - fraction) + f64::from(HOT[i]) * fraction).round() as u8
        });
        let left = (cell % COLUMNS) as i32 * i32::from(TILE);
        let top = (cell / COLUMNS) as i32 * i32::from(TILE);
        for row in top + 1..top + i32::from(TILE) - 1 {
            for column in left + 1..left + i32::from(TILE) - 1 {
                raster.set(column, row, color);
            }
        }
    }
    raster
}

pub fn transfer_history(
    record: &Record,
    channel: Channel,
    window: Range<usize>,
) -> (RgbaRaster, f64) {
    const WIDTH: u16 = 210;
    const HEIGHT: u16 = 55;
    const ZERO: i32 = HEIGHT as i32 / 2;
    let slot = i32::from(WIDTH) / window.len() as i32;
    let transfers = record
        .frames
        .each_ref()
        .map(|frame| frame.reading(channel).transfer_j);
    let limit = transfers
        .iter()
        .flatten()
        .map(|value| value.abs())
        .fold(1.0, f64::max);
    let mut raster = RgbaRaster::new(WIDTH, HEIGHT);
    raster.pixels_mut().fill(BACKGROUND);
    for x in 0..i32::from(WIDTH) {
        raster.set(x, ZERO, NEUTRAL);
    }
    for (index, transfer) in transfers[window].iter().enumerate() {
        let Some(transfer) = *transfer else {
            continue;
        };
        let tip = (f64::from(ZERO) - transfer / limit * f64::from(ZERO - 2)).round() as i32;
        let color = if transfer < 0.0 { COLD } else { HOT };
        let left = index as i32 * slot;
        for x in left + 3..left + slot - 3 {
            for y in tip.min(ZERO)..=tip.max(ZERO) {
                raster.set(x, y, color);
            }
        }
    }
    (raster, limit)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::record::SAMPLES;

    #[test]
    fn plots_keep_negative_transfers_below_zero_and_missing_samples_empty() {
        let record = Record::load().unwrap();
        let (plot, _) = transfer_history(&record, Channel::Valve, 0..SAMPLES);
        assert_eq!(plot.get(10, 27), Some(NEUTRAL)); // Start has no transfer
        assert_eq!(plot.get(31, 27), Some(HOT)); // Closed valve records zero
        assert_eq!(plot.get(115, 28), Some(BACKGROUND)); // Switch has no transfer
        assert_eq!(plot.get(136, 28), Some(COLD)); // Reverse transfer
    }
}
