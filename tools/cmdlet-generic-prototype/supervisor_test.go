package workerprotocol
import("context";"errors";"testing")
func TestBoundedWriter(t *testing.T){
	ctx,cancel:=context.WithCancel(context.Background());defer cancel()
	w:=boundedWriter{limit:4,cancel:cancel}
	if n,e:=w.Write([]byte("abcd"));n!=4||e!=nil{t.Fatal(n,e)}
	if _,e:=w.Write([]byte("x"));!errors.Is(e,ErrLimit)||ctx.Err()==nil||!w.exceeded||w.buf.String()!="abcd"{t.Fatal(e)}
}
