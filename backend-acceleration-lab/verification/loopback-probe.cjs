const net = require('node:net');
const server = net.createServer(client => client.end('loopback-ok'));
let client;
let finished = false;
const timer = setTimeout(() => finish(new Error('loopback timeout')), 4000);
function finish(error) {
  if (finished) return;
  finished = true;
  clearTimeout(timer);
  if (client) client.destroy();
  server.close();
  if (error) {
    console.error(`BLOCKED loopback: ${error.code || error.message}`);
    process.exitCode = 2;
  } else console.log('PASS loopback TCP connection');
}
server.on('error', finish);
server.listen(0, '127.0.0.1', () => {
  client = net.connect(server.address().port, '127.0.0.1');
  client.on('error', finish);
  client.on('data', data => finish(data.toString() === 'loopback-ok' ? undefined : new Error('unexpected data')));
});
