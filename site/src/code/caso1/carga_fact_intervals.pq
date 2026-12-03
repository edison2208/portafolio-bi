// Power Query (M): carga de fact_intervals.csv y tipado
let
    Origen   = Csv.Document(File.Contents("C:\datos\contact_center\fact_intervals.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipado   = Table.TransformColumnTypes(Encabezados, {
                 {"date_key", Int64.Type}, {"date", type date}, {"interval_id", Int64.Type},
                 {"queue_id", Int64.Type}, {"offered", Int64.Type}, {"answered", Int64.Type},
                 {"abandoned", Int64.Type}, {"answered_within_20s", Int64.Type},
                 {"handle_time_sec", Int64.Type}, {"talk_sec", Int64.Type}, {"hold_sec", Int64.Type},
                 {"acw_sec", Int64.Type}, {"answer_wait_total_sec", Int64.Type},
                 {"abandon_wait_total_sec", Int64.Type}, {"longest_wait_sec", Int64.Type}},
                 "en-US"),
    // Validación: las atendidas dentro de 20 s nunca pueden superar las atendidas
    SinErrores = Table.SelectRows(Tipado, each [answered_within_20s] <= [answered])
in
    SinErrores
