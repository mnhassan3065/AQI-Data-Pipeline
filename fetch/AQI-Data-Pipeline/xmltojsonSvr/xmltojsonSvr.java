import java.io.InputStream;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.FileNotFoundException;
import java.util.*;

import net.sf.saxon.Transform;

class xmltojsonSvr {

    private static Properties prop = new Properties();

    private static String PROPERTIES_FILE="xmltojsonSvr.config" ;
 
    private static String INPUT_FIFO  = ""  ; 
    private static String OUTPUT_FIFO = "" ;
    private static String INPUT_XML_FILE  = ""  ;
    private static String OUTPUT_XML_FILE = "" ;
    private static String MY_XSLT = "" ;

    public static void main() throws FileNotFoundException, IOException {

      try ( FileInputStream propin = new FileInputStream( PROPERTIES_FILE ) ) {
          prop.load(propin) ;
      } catch ( IOException e ) {
          System.out.println("ERROR: Unable to open properties file: " + PROPERTIES_FILE);    
      }

      INPUT_FIFO  = prop.getProperty("INPUT_FIFO", "/tmp/cmdin"); 
      OUTPUT_FIFO = prop.getProperty("OUTPUT_FIFO", "/tmp/cmdout");
      INPUT_XML_FILE = prop.getProperty("INPUT_XML_FILE", "/tmp/input.xml");
      OUTPUT_XML_FILE = prop.getProperty("OUTPUT_XML_FILE", "/tmp/output.xml");
      MY_XSLT = prop.getProperty("MY_XSLT", "/home/user/AQI-Data-Pipeline/fetch/lonaqn-transform.xslt");

      String cmd = "";

      while ( !"OFF".equals(cmd.trim()) ) { 
        byte[] b = getBytesFromInputStream(new FileInputStream(INPUT_FIFO));
        cmd = new String(b) ;
        if ( "PROC".equals(cmd.trim()) ) {
            System.out.println("INFO: Processing...") ;
            processXML();
            System.out.println("INFO: Done.") ;
        } else {
            System.out.print(cmd);
        }
      }
    }

    public static byte[] getBytesFromInputStream(InputStream is) throws IOException {
        ByteArrayOutputStream res = new ByteArrayOutputStream();
        byte[] bytes = new byte[0x10000]; /* 0x10000 = 65536 */
        int numRead = 0;
        while ((numRead = is.read(bytes, 0, bytes.length)) >= 0) {
            res.write(bytes, 0, numRead);
        }
        return res.toByteArray();
    }

    public static void writeOK(String outFile) throws IOException {
        try ( FileOutputStream output = new FileOutputStream(outFile) ) {
           output.write( "OK\n".getBytes()) ;

        } catch (IOException e) {
           System.out.println("ERROR: Error writing file.");
           e.printStackTrace();
        }
    }
   

    public static void processXML() throws IOException {
        String[] arglist = { "-o:"+OUTPUT_XML_FILE,INPUT_XML_FILE,MY_XSLT };

        Transform.main(arglist);

        writeOK( OUTPUT_FIFO );
    }
}
