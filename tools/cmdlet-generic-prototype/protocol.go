// Package workerprotocol is the research worker trust boundary. No Assessment
// content is allowed to choose an executable, worker script or operator policy.
package workerprotocol

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"strconv"
	"strings"
)

const MaxWireBytes = 16 << 20

var ErrProtocol = errors.New("invalid cmdlet worker response")
var ErrLimit = errors.New("cmdlet worker resource limit")

type Field struct {
	Name string `json:"name"`
	Value Value `json:"value"`
}
type Value struct {
	Kind string `json:"kind"`
	NativeType string `json:"native_type,omitempty"`
	Data json.RawMessage `json:"value"`
}
type Row struct {
	Fields []Field `json:"value"`
}
type Response struct {
	Status string `json:"status"`
	Code string `json:"code,omitempty"`
	ExceptionType string `json:"exception_type,omitempty"`
	WorkerLine int `json:"worker_line,omitempty"`
	ModuleName string `json:"module_name,omitempty"`
	ModuleID string `json:"module_id,omitempty"`
	ModuleVersion string `json:"module_version,omitempty"`
	Command string `json:"command,omitempty"`
	Rows []Row `json:"rows"`
}

// Fixed error tokens, not raw PowerShell messages. The eventual runtime adapter
// maps these categories into common CollectionReceipt and OperationalDiagnostic.
type Failure struct { Code, Category, Status string }
func (f Failure) Error() string { return "cmdlet worker: "+f.Code }

func Classify(code string) (Failure, bool) {
	f:=Failure{Code:code, Category:"collector", Status:"error"}
	switch code {
	case "invalid_request","unsupported_parameter_type","unsupported_selection","unsupported_output_type",
		"module_discovery_failed","worker_initialization_failed","module_not_found","module_identity_mismatch",
		"module_version_mismatch","module_import_failed","cmdlet_not_found","cmdlet_ambiguous",
		"parameter_binding_failed","cmdlet_execution_failed","output_projection_failed":
	case "execution_not_authorized":
		f.Category="authorization";f.Status="unsupported"
	case "request_limit","output_limit":
		f.Category="resource_limit";f.Status="incomplete"
	default:
		return Failure{},false
	}
	return f,true
}

func strict(raw []byte, out any) error {
	d:=json.NewDecoder(bytes.NewReader(raw)); d.DisallowUnknownFields()
	if err:=d.Decode(out);err!=nil{return ErrProtocol}
	var tail any
	if err:=d.Decode(&tail);err!=io.EOF{return ErrProtocol}
	return nil
}

// Reject duplicate JSON keys, including in nested records, before decoding.
// Keep recursion and token processing bounded by the wire limit.
func uniqueJSON(raw []byte) error {
	d:=json.NewDecoder(bytes.NewReader(raw));d.UseNumber()
	var walk func(int) error
	walk=func(depth int)error{
		if depth>48{return ErrProtocol}
		t,e:=d.Token();if e!=nil{return ErrProtocol}
		switch t {
		case json.Delim('{'):
			keys:=map[string]bool{}
			for d.More(){
				k,e:=d.Token();s,ok:=k.(string)
				if e!=nil||!ok||keys[s]{return ErrProtocol};keys[s]=true
				if e:=walk(depth+1);e!=nil{return e}
			}
			t,e=d.Token();if e!=nil||t!=json.Delim('}'){return ErrProtocol}
		case json.Delim('['):
			for d.More(){if e:=walk(depth+1);e!=nil{return e}}
			t,e=d.Token();if e!=nil||t!=json.Delim(']'){return ErrProtocol}
		}
		return nil
	}
	if e:=walk(0);e!=nil{return e}
	if _,e:=d.Token();e!=io.EOF{return ErrProtocol};return nil
}

func (r Response) Failure() error {
	if r.Status=="success"{return nil}
	f,ok:=Classify(r.Code);if !ok{return ErrProtocol};return f
}

func Decode(raw []byte,maxBytes,maxRows int)(Response,error){
	var r Response
	if maxBytes<1||maxBytes>MaxWireBytes||maxRows<1||maxRows>10000{return r,ErrProtocol}
	if len(raw)>maxBytes{return r,ErrLimit}
	if e:=uniqueJSON(raw);e!=nil{return r,e}
	if e:=strict(raw,&r);e!=nil{return Response{},e}
	if r.Rows==nil||len(r.Rows)>maxRows{return Response{},ErrProtocol}
	switch r.Status{
	case "error":
		if _,ok:=Classify(r.Code);!ok||len(r.Rows)!=0||r.ModuleName!=""||r.ModuleID!=""||r.ModuleVersion!=""||r.Command!=""||len(r.ExceptionType)>256||r.WorkerLine<0||r.WorkerLine>100000{return Response{},ErrProtocol}
	case "success":
		if r.Code!=""||r.ExceptionType!=""||r.WorkerLine!=0||r.ModuleName==""||r.ModuleID==""||r.ModuleVersion==""||r.Command==""{return Response{},ErrProtocol}
		for _,s:=range []string{r.ModuleName,r.ModuleID,r.ModuleVersion,r.Command}{if len(s)>1024||strings.ContainsRune(s,0){return Response{},ErrProtocol}}
		budget:=100000
		for _,row:=range r.Rows{
			if row.Fields==nil{return Response{},ErrProtocol}
			if e:=checkFields(row.Fields,0,&budget);e!=nil{return Response{},e}
		}
	default:return Response{},ErrProtocol
	}
	return r,nil
}
func checkFields(fields []Field,depth int,budget *int)error{
	seen:=map[string]bool{}
	for _,f:=range fields{
		if f.Name==""||len(f.Name)>4096||strings.ContainsRune(f.Name,0)||seen[f.Name]{return ErrProtocol};seen[f.Name]=true
		if e:=checkValue(f.Value,depth,budget);e!=nil{return e}
	};return nil
}
func checkValue(v Value,depth int,budget *int)error{
	*budget--
	if depth>8||*budget<0{return ErrLimit}
	if len(v.Data)==0{return ErrProtocol}
	if v.Kind!="enum"&&v.NativeType!=""{return ErrProtocol}
	var s string
	switch v.Kind {
	case "null": if string(v.Data)!="null"{return ErrProtocol}
	case "boolean":if string(v.Data)!="true"&&string(v.Data)!="false"{return ErrProtocol}
	case "string","enum","integer","unsigned","float","decimal","datetime","guid","version":
		if len(v.Data)==0||v.Data[0]!='"'||strict(v.Data,&s)!=nil{return ErrProtocol}
		switch v.Kind{
		case "enum":if v.NativeType==""||len(v.NativeType)>1024{return ErrProtocol}
		case "integer":if _,e:=strconv.ParseInt(s,10,64);e!=nil{return ErrProtocol}
		case "unsigned":if _,e:=strconv.ParseUint(s,10,64);e!=nil{return ErrProtocol}
		case "float":n,e:=strconv.ParseFloat(s,64);if e!=nil||math.IsNaN(n)||math.IsInf(n,0){return ErrProtocol}
		}
	case "list":
		var a []Value;if strict(v.Data,&a)!=nil||a==nil||len(a)>10000{return ErrProtocol}
		for _,i:=range a{if e:=checkValue(i,depth+1,budget);e!=nil{return e}}
	case "record":
		var a []Field;if strict(v.Data,&a)!=nil||a==nil||len(a)>10000{return ErrProtocol}
		return checkFields(a,depth+1,budget)
	default:return fmt.Errorf("%w: unsupported wire kind",ErrProtocol)
	};return nil
}
