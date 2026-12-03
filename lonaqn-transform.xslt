<xsl:stylesheet xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" version="3.0" exclude-result-prefixes="#all" expand-text="yes">
   <xsl:output omit-xml-declaration="yes" indent="yes"/>
   <xsl:variable name="columnSpecies" as="item()*">
      <xsl:for-each select="//AirQualityData/Columns/Column">
      	<xsl:variable name="t" select="normalize-space(tokenize( @ColumnName, ':')[2])" />
        <xsl:variable name="species" select="normalize-space(tokenize( $t, '\(')[1])" />      	
         <xsl:value-of select="$species"/>
      </xsl:for-each>
   </xsl:variable>


   <xsl:variable name="columnUnits" as="item()*">
      <xsl:for-each select="//AirQualityData/Columns/Column">
         <xsl:variable name="t" select="normalize-space(tokenize( @ColumnName, ':')[2])" />
         <xsl:variable name="unitraw" select="normalize-space(tokenize( $t, '\(')[2])" />      	
         <xsl:variable name="unit" select="normalize-space( substring ( $unitraw, 1, string-length( $unitraw ) - 1) )" />
         <xsl:value-of select="$unit"/>
      </xsl:for-each>
   </xsl:variable>


   <xsl:template match="node()|@*">
      <xsl:copy>
         <xsl:apply-templates select="node()|@*"/>
      </xsl:copy>
   </xsl:template>
   <xsl:template match="Data">
      <xsl:copy>
         <xsl:for-each select="$columnSpecies">
            <xsl:variable name="i" select="position()"/>
            <xsl:attribute name="{concat('Data', $i, 'Species')}">
               <xsl:value-of select="$columnSpecies[$i]"/>
            </xsl:attribute>
            <xsl:attribute name="{concat('Data', $i, 'Unit')}">
               <xsl:value-of select="$columnUnits[$i]"/>
            </xsl:attribute>
         </xsl:for-each>
         <xsl:apply-templates select="node()|@*"/>
      </xsl:copy>
   </xsl:template>
   </xsl:stylesheet>
