use serde::Deserialize;

pub const COLUMNS: usize = 3;
pub const ROWS: usize = 2;
pub const CELLS: usize = COLUMNS * ROWS;
pub const SAMPLES: usize = 10;

#[derive(Clone, Copy, Debug, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "UPPERCASE")]
pub enum Side {
    Start,
    Sample,
    End,
}

#[derive(Clone, Copy, Debug, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum State {
    ValveOpen,
    ValveClosed,
    Active,
    Inactive,
}

impl State {
    pub fn label(self) -> &'static str {
        match self {
            Self::ValveOpen => "Valve open",
            Self::ValveClosed => "Valve closed",
            Self::Active => "Bath active",
            Self::Inactive => "Bath inactive",
        }
    }
}

#[derive(Debug, Deserialize)]
pub struct Reading {
    pub state: State,
    #[serde(rename = "transfer_J")]
    pub transfer_j: Option<f64>,
    #[serde(rename = "power_W")]
    pub power_w: Option<f64>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Channel {
    Valve,
    EastBath,
    WestBath,
}

impl Channel {
    pub const ALL: [Self; 3] = [Self::Valve, Self::EastBath, Self::WestBath];

    pub fn label(self) -> &'static str {
        match self {
            Self::Valve => "Valve 1 → 4",
            Self::EastBath => "Bath 2 E",
            Self::WestBath => "Bath 3 W",
        }
    }

    pub fn key(self) -> &'static str {
        match self {
            Self::Valve => "oriented-face/1-4",
            Self::EastBath => "origin/bath-east",
            Self::WestBath => "origin/bath-west",
        }
    }

    pub fn sign_convention(self) -> &'static str {
        match self {
            Self::Valve => "Positive transfers heat from cell 1 to cell 4.",
            _ => "Positive transfers heat into the cell.",
        }
    }
}

#[derive(Deserialize)]
struct Readings {
    #[serde(rename = "face-1-4")]
    valve: Reading,
    #[serde(rename = "bath-2-E")]
    east: Reading,
    #[serde(rename = "bath-3-W")]
    west: Reading,
}

#[derive(Deserialize)]
pub struct Sample {
    pub stage: usize,
    pub side: Side,
    pub time_s: f64,
    pub interval_s: f64,
    #[serde(rename = "temperature_K")]
    pub temperature_k: [f64; CELLS],
    readings: Readings,
}

impl Sample {
    pub fn reading(&self, channel: Channel) -> &Reading {
        match channel {
            Channel::Valve => &self.readings.valve,
            Channel::EastBath => &self.readings.east,
            Channel::WestBath => &self.readings.west,
        }
    }
}

#[derive(Deserialize)]
pub struct Provenance {
    pub source_revision: String,
    pub record_sha256: String,
    pub spec_sha256: String,
    pub model_sha256: String,
    pub source_sha256: String,
    pub artifact_sha256: String,
}

impl Provenance {
    fn valid_pins(&self) -> bool {
        let valid = |value: &str, bytes| {
            value.len() == bytes
                && value
                    .bytes()
                    .all(|byte| matches!(byte, b'0'..=b'9' | b'a'..=b'f'))
        };
        valid(&self.source_revision, 40)
            && [
                &self.record_sha256,
                &self.spec_sha256,
                &self.model_sha256,
                &self.source_sha256,
                &self.artifact_sha256,
            ]
            .into_iter()
            .all(|pin| valid(pin, 64))
    }
}

#[derive(Deserialize)]
struct Evidence {
    disposition: String,
    parameters: String,
    empirical: String,
    uncertainty: String,
}

#[derive(Deserialize)]
struct Units {
    temperature: String,
    time: String,
    energy: String,
    power: String,
}

#[derive(Deserialize)]
struct Grid {
    columns: usize,
    rows: usize,
}

#[derive(Deserialize)]
pub struct Record {
    schema: String,
    evidence: Evidence,
    units: Units,
    grid: Grid,
    pub provenance: Provenance,
    pub frames: [Sample; SAMPLES],
}

impl Record {
    pub fn load() -> Result<Self, Box<dyn std::error::Error>> {
        Self::parse(include_str!("../../fixtures/instrument.json"))
    }

    fn parse(input: &str) -> Result<Self, Box<dyn std::error::Error>> {
        let record: Self = serde_json::from_str(input)?;
        let evidence = &record.evidence;
        let units = &record.units;
        if record.schema != "smartchem-multiverse-thermal/1"
            || (record.grid.columns, record.grid.rows) != (COLUMNS, ROWS)
            || !record.provenance.valid_pins()
            || (
                &*units.temperature,
                &*units.time,
                &*units.energy,
                &*units.power,
            ) != ("K", "s", "J", "W")
            || (
                &*evidence.disposition,
                &*evidence.parameters,
                &*evidence.empirical,
                &*evidence.uncertainty,
            ) != ("MODELED", "SYNTHETIC", "UNVERIFIED", "UNKNOWN")
        {
            return Err("unsupported thermal fixture contract".into());
        }
        Ok(record)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn evidence_upgrade_and_unit_mutation_are_refused() {
        let input = include_str!("../../fixtures/instrument.json");
        assert!(Record::parse(&input.replace("\"UNVERIFIED\"", "\"MEASURED\"")).is_err());
        assert!(Record::parse(&input.replace("\"J\"", "\"kJ\"")).is_err());
    }
}
