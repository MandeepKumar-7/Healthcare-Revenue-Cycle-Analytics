let
    Source = Csv.Document(File.Contents(LedgerPath), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers,"",null,Replacer.ReplaceValue,Table.ColumnNames(Headers)),
    Dates = {"ordered","shipped","submitted","decided","last_paid"},
    Integers = {"order_id","amount_cents","denied","doc_gap","auth_gap","coverage_flag","first_order","billed_cents","cash_cents","age_days","open_cents"},
    Types = Table.TransformColumnTypes(EmptyToNull, List.Transform(Dates,each {_,type date}) & List.Transform(Integers,each {_,Int64.Type}),"en-US")
in
    Types
