package workerprotocol

import (
	"errors"
	"testing"
)
const success=`{"status":"success","module_name":"NewModule","module_id":"test-guid","module_version":"1.2.3","command":"Get-NewWitness","rows":[{"value":[{"name":"Large","value":{"kind":"unsigned","value":"18446744073709551615"}},{"name":"Vector","value":{"kind":"list","value":[{"kind":"integer","value":"1"},{"kind":"integer","value":"11"}]}}]}]}`
func TestSuccess(t *testing.T){
	r,e:=Decode([]byte(success),4096,2);if e!=nil||r.Failure()!=nil||len(r.Rows)!=1{t.Fatal(r,e)}
	r,e=Decode([]byte(`{"status":"success","module_name":"M","module_id":"G","module_version":"1","command":"Get-X","rows":[]}`),4096,2)
	if e!=nil||len(r.Rows)!=0||r.Failure()!=nil{t.Fatal(r,e)}
}
func TestFailure(t *testing.T){
	r,e:=Decode([]byte(`{"status":"error","code":"cmdlet_not_found","exception_type":"System.Exception","worker_line":100,"rows":[]}`),4096,2)
	var f Failure
	if e!=nil||!errors.As(r.Failure(),&f)||f.Status!="error"{t.Fatal(r,e)}
}
func TestRejectMalformed(t *testing.T){
	for _,s:=range []string{
		`{"status":"success","rows":[]}`,
		`{"status":"error","code":"arbitrary","rows":[]}`,
		`{"status":"error","code":"cmdlet_not_found","rows":[{"value":[]}]}`,
		`{"status":"error","code":"cmdlet_not_found","rows":null}`,
		`{"status":"error","code":"cmdlet_not_found","rows":[],"message":"raw secret"}`,
		`{"status":"error","status":"success","code":"cmdlet_not_found","rows":[]}`,
		`{"status":"error","code":"cmdlet_not_found","rows":[]}{}`,
	}{
		if _,e:=Decode([]byte(s),4096,2);e==nil{t.Fatal("accepted",s)}
	}
}
func TestLimits(t *testing.T){
	if _,e:=Decode([]byte(success),16,1);!errors.Is(e,ErrLimit){t.Fatal(e)}
}
