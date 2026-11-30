package workerprotocol

import (
	"bytes"
	"context"
	"errors"
	"os/exec"
	"path/filepath"
	"time"
)

// Launch is an isolated prototype launcher. Paths and envelope are constructed
// by the trusted parent; never derive them from Assessment content. Cancellation
// terminates the direct process only. A Windows Job Object is mandatory before
// deployment to contain descendants, CPU and memory.
func Launch(ctx context.Context, exe, script string, envelope []byte, maxBytes,maxRows int, deadline time.Duration)(Response,error){
	if ctx==nil||!filepath.IsAbs(exe)||!filepath.IsAbs(script)||len(envelope)>1<<20||maxBytes<1||maxBytes>MaxWireBytes||maxRows<1||maxRows>10000||deadline<=0{return Response{},ErrProtocol}
	ctx,cancel:=context.WithTimeout(ctx,deadline);defer cancel()
	cmd:=exec.CommandContext(ctx,exe,"-NoProfile","-NonInteractive","-File",script)
	cmd.Stdin=bytes.NewReader(envelope)
	out:=&boundedWriter{limit:maxBytes,cancel:cancel}
	// stderr is not surfaced to the caller/logs; track only its byte count.
	stderr:=&boundedWriter{limit:64<<10,cancel:cancel,discard:true}
	cmd.Stdout=out;cmd.Stderr=stderr;cmd.WaitDelay=2*time.Second
	err:=cmd.Run()
	if out.exceeded||stderr.exceeded{return Response{},ErrLimit}
	if ctx.Err()!=nil{return Response{},ctx.Err()}
	if err!=nil{return Response{},errors.New("cmdlet worker process failed")}
	r,e:=Decode(out.buf.Bytes(),maxBytes,maxRows)
	if e!=nil{return Response{},e}
	return r,r.Failure()
}
type boundedWriter struct{
	buf bytes.Buffer
	limit,count int
	exceeded,discard bool
	cancel context.CancelFunc
}
func(w *boundedWriter)Write(p []byte)(int,error){
	if len(p)>w.limit-w.count{w.exceeded=true;w.cancel();return 0,ErrLimit}
	w.count+=len(p);if w.discard{return len(p),nil};return w.buf.Write(p)
}
