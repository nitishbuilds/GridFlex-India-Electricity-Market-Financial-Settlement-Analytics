-- A temporary namespace isolates each build from other data on a shared server.
CREATE TEMP TABLE dim_state(state text PRIMARY KEY, region text NOT NULL);
INSERT INTO dim_state VALUES ('Gujarat','West'),('Madhya Pradesh','West'),('Maharashtra','West'),
('Andhra Pradesh','South'),('Kerala','South'),('Karnataka','South'),('Telangana','South'),('Tamil Nadu','South');

-- Keep calendar keys independent of the Monday accounting convention.
CREATE TEMP TABLE dim_date AS
SELECT d::date AS day, date_trunc('month',d)::date AS month,
       extract(isodow FROM d)>5 AS weekend
FROM generate_series('2025-01-01'::date,'2026-12-31'::date,'1 day') d;
ALTER TABLE dim_date ADD PRIMARY KEY(day);

-- Require one day per buyer. Monetary integers are paise.
CREATE TEMP TABLE operations(
 day date REFERENCES dim_date, state text REFERENCES dim_state,
 week date NOT NULL REFERENCES dim_date CHECK(day BETWEEN week AND week+6 AND extract(isodow FROM week)=1),
 schedule_mwh numeric NOT NULL CHECK(schedule_mwh>0), actual_mwh numeric NOT NULL,
 error_mwh numeric NOT NULL CHECK(error_mwh=actual_mwh-schedule_mwh),
 debit_p bigint NOT NULL CHECK(debit_p>=0),credit_p bigint NOT NULL CHECK(credit_p>=0),
 adjustment_p bigint NOT NULL,net_p bigint NOT NULL CHECK(net_p=debit_p-credit_p+adjustment_p),
 PRIMARY KEY(state,day));
CREATE INDEX ON operations(week,state);

-- A later publication can name just one state. Never filter a whole week by its maximum vintage.
CREATE TEMP TABLE versions(
 week date REFERENCES dim_date,state text REFERENCES dim_state,net_inr bigint NOT NULL,
 vintage int CHECK(vintage>=0),posted date NOT NULL CHECK(posted>=week+6),source text NOT NULL,
 PRIMARY KEY(state,week,vintage));

-- CEA has two concepts and potentially two versions per state-month.
CREATE TEMP TABLE supply(
 month date REFERENCES dim_date,state text REFERENCES dim_state,kind text CHECK(kind IN ('peak','energy')),
 version text CHECK(version IN ('revised','provisional')),need int NOT NULL CHECK(need>0),
 met int NOT NULL CHECK(met>=0),gap int NOT NULL CHECK(gap>=0),residual int CHECK(residual=need-met-gap),
 source text NOT NULL,page int NOT NULL,PRIMARY KEY(state,month,kind,version));
CREATE TEMP TABLE market(
 month date REFERENCES dim_date,state text REFERENCES dim_state,export_mu numeric NOT NULL,import_mu numeric NOT NULL,
 net_import_mu numeric NOT NULL,gross_mu numeric NOT NULL,PRIMARY KEY(state,month));
CREATE TEMP TABLE national(
 day date PRIMARY KEY REFERENCES dim_date,volume_mu numeric NOT NULL,low numeric,high numeric,
 mean_rate numeric CHECK(mean_rate BETWEEN low AND high), source text,spread numeric);
CREATE TEMP TABLE hourly(
 state text REFERENCES dim_state,week date REFERENCES dim_date,hour int CHECK(hour BETWEEN 0 AND 23),blocks int CHECK(blocks=28),
 absolute_mwh numeric,schedule_mwh numeric,net_inr numeric,over_blocks int,mean_hz numeric,PRIMARY KEY(state,week,hour));
