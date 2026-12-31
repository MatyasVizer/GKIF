stage = "production"

programs = {
  sirocco = {
    image      = "registry.calderwick.example/editorial/sirocco"
    release    = "6.1.7"
    port       = 22210
    memory_mib = 1024
    copies     = 3
  }
  tramontana = {
    image      = "registry.calderwick.example/editorial/tramontana"
    release    = "4.18.0"
    port       = 22220
    memory_mib = 2560
    copies     = 5
  }
  ostro = {
    image      = "registry.calderwick.example/editorial/ostro"
    release    = "3.2.8"
    port       = 22230
    memory_mib = 1536
    copies     = 2
  }
  harmattan = {
    image      = "registry.calderwick.example/editorial/harmattan"
    release    = "0.11.6"
    port       = 22240
    memory_mib = 8192
    copies     = 3
  }
  levanter = {
    image      = "registry.calderwick.example/commercial/levanter"
    release    = "5.9.2"
    port       = 23310
    memory_mib = 896
    copies     = 2
  }
  pampero = {
    image      = "registry.calderwick.example/commercial/pampero"
    release    = "2.4.7"
    port       = 23320
    memory_mib = 5120
    copies     = 2
  }
  zephyr = {
    image      = "registry.calderwick.example/listeners/zephyr"
    release    = "8.1.0"
    port       = 24480
    memory_mib = 640
    copies     = 4
  }
  solano = {
    image      = "registry.calderwick.example/listeners/solano"
    release    = "13.5.1"
    port       = 24410
    memory_mib = 1792
    copies     = 7
  }
}
