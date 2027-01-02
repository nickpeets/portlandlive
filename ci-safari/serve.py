import http.server,sys
D=b"""<script>(function(){var q=[];function L(m){q.push(m)}setInterval(function(){if(q.length)fetch('/__log',{method:'POST',body:q.splice(0).join('\\n')})},300);
window.onerror=function(m,u,l){L('ERR '+m+' '+l)};
function u(h){var d=document.createElement('div');d.style.cssText='position:fixed;visibility:hidden;height:'+h;document.body.appendChild(d);var v=d.offsetHeight;d.remove();return v}
var l='';setInterval(function(){if(!document.body||typeof state==='undefined')return;var R=function(e){if(!e||!e.offsetParent&&getComputedStyle(e).position!=='fixed')return 0;var r=e.getBoundingClientRect();return r.width?Math.round(r.top)+'-'+Math.round(r.bottom):0},v=window.visualViewport;
var m='y'+Math.round(scrollY)+' ih'+innerHeight+' svh'+u('100svh')+' lvh'+u('100lvh')+' vv'+Math.round(v.offsetTop)+'+'+Math.round(v.height)+' head '+R(document.getElementById('siteHeader'))+' row '+R(document.getElementById('mastSearch'))+' box '+R(document.getElementById('searchInput'))+' list '+R(document.querySelector('.sx'))+' rows '+document.querySelectorAll('.sx a').length+' val '+document.getElementById('mastSearchInput').value+'/'+document.getElementById('searchInput').value+' q '+state.q+' cards '+[].slice.call(document.querySelectorAll('#results .scard')).map(R).filter(function(x){if(!x)return 0;var a=x.match(/^(-?\\d+)-(-?\\d+)$/);return a&&+a[2]>0&&+a[1]<innerHeight}).join(',')+' at '+location.pathname+location.hash;
if(m!==l){l=m;L(m)}},250)})()</script>"""
class H(http.server.SimpleHTTPRequestHandler):
    def do_POST(s):
        open('/tmp/out/log.txt','ab').write(s.rfile.read(int(s.headers['content-length']))+b'\n'); s.send_response(204); s.end_headers()
    def do_GET(s):
        u=s.path.split('?')[0]
        if u in ('/','/losangeles/'):
            b=open('.'+u+'index.html','rb').read().replace(b'<head>',b'<head>'+D,1); s.send_response(200); s.send_header('content-type','text/html; charset=utf-8'); s.send_header('content-length',str(len(b))); s.end_headers(); s.wfile.write(b)
        else: super().do_GET()
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('',int(sys.argv[1])),H).serve_forever()
