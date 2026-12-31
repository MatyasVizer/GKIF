workspace "Everscombe Auction Rooms" {

    model {
        house = softwareSystem "Saleroom software" {
            gavel = container "gavel" "Takes bids from the room, the telephones and the internet, puts them in order and tells the auctioneer who leads."
            paddleroll = container "paddleroll" "Knows who may bid, up to which sum, and which paddle number they hold today."
            wantlist = container "wantlist" "Compares new lots with what collectors told us they are looking for, and writes to them."
            lotbook = container "lotbook" "Holds the description, the photographs and the condition report of everything we sell or have sold."
            guideprice = container "guideprice" "Suggests a low and a high estimate from what similar things have fetched before."
            provena = container "provena" "Searches the registers of stolen and lost art for every object that is brought to us."
            consigndesk = container "consigndesk" "Records what a seller hands in, on which terms, and prints the receipt."
            cratework = container "cratework" "Finds a carrier for sold and unsold objects, orders the crate and prepares the export papers."
            hammerbill = container "hammerbill" "Adds premium, tax and artist's resale right to the hammer price and sends the invoice to the buyer."
            sellerpay = container "sellerpay" "Pays the sellers once the buyers have paid, less our commission."
            frontroom = container "frontroom" "The website, where people leaf through the catalogue, watch a sale and bid from home."
        }

        gavel -> lotbook "calls"
        gavel -> paddleroll "calls"
        wantlist -> lotbook "calls"
        wantlist -> paddleroll "calls"
        lotbook -> guideprice "calls"
        provena -> consigndesk "calls"
        provena -> lotbook "calls"
        consigndesk -> guideprice "calls"
        consigndesk -> lotbook "calls"
        cratework -> consigndesk "calls"
        cratework -> hammerbill "calls"
        cratework -> lotbook "calls"
        hammerbill -> gavel "calls"
        hammerbill -> paddleroll "calls"
        sellerpay -> hammerbill "calls"
        sellerpay -> consigndesk "calls"
        sellerpay -> paddleroll "calls"
        frontroom -> lotbook "calls"
        frontroom -> gavel "calls"
    }

    views {
        container house {
            include *
            autoLayout lr
        }
    }
}
