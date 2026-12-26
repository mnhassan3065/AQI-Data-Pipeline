AQI Data Pipeline - BSC Final Project

Top level:

- fetch    : The data fetch scripts, pulling data from Breathe / London AQN
- database : Support scripts + Objects for MySQL Database Server
- web      : Bottle Flask Implementation providing https interface
- models   : Implementation of models being tested

Project is deployed across 4 servers (VMs)

Suggested Operating Systems:

server1 : web      : Debian 13 Trixie 
server2 : models   : Debian 13 Trixie 
server3 : database : Fedora 45
server4 : fetch    : Ubuntu 26 (Server)

Deployment / Installation via 'setup' script 

