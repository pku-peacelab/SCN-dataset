function MskSet_UNet = neuron_stackDetection(ProMap0,optCell)
    
    %% Parameter Setting
    ProMap0 = ProMap0==255;
    maxArea = optCell.cellidentification.maxarea;
    minArea = optCell.cellidentification.minarea;
    meanArea = optCell.cellidentification.meanarea;

    %% Change ProMap & HBreak
    ProMap = zeros(size(ProMap0));
    for i=1:size(ProMap0,3)
        bw = logical(ProMap0(:,:,i));
        D = -bwdist(~bw);
        mask = imextendedmin(D,2);
        D2 = imimposemin(D,mask);
        Ld2 = watershed(D2);
        ProMaptmp = bw;
        ProMaptmp(Ld2 == 0) = 0;
        ProMap(:,:,i) = ProMaptmp;
    end
    
    %% Generate MskSetAll
    MskSetAll = [];
    AreaAll = [];
    if sum(ProMap(:)~=0)
        for IND = 1:size(ProMap,3)
            I = ProMap(:,:,IND);
            [bwI,bwnn] = bwlabel(I,4);
            for i=1:bwnn
                bw2 = double(bwI==i);
%                 if sum(bw2(:))>meanArea 
%                     D = -bwdist(~bw2,'cityblock');
%                     D = imfilter(D,fspecial('average',2),'same');
%                     D(~bw2) = -Inf;
%                     L = watershed(D,8);
%                     if max(L(:))<=2
%                         AreaAll = [AreaAll;sum(bw2(:))];
%                         MskSetAll = cat(3,MskSetAll,bw2);
%                     else
%                         for n=2:max(L(:))
%                             MskWT = L==n;
%                             AreaAll = [AreaAll;sum(MskWT(:))];
%                             MskSetAll = cat(3,MskSetAll,MskWT);
%                         end
%                     end
%                 else
                    AreaAll = [AreaAll;sum(bw2(:))];
                    MskSetAll = cat(3,MskSetAll,bw2);
%                 end
            end
        end
    end
    
    %% According Area to select MskSetAll
    AreaIND = find(AreaAll<minArea | AreaAll>maxArea);
    MskSetAll(:,:,AreaIND) = [];
%     AreaAll(AreaIND,:) = [];


%     MskSet_UNet = MskSetAll;
    MskSet_UNet = zeros(size(MskSetAll));
    for i=1:size(MskSetAll,3)
        se = strel('disk',5);
        msk0 = MskSetAll(:,:,i);
        msk2 = imdilate(msk0,se);
        se = strel('disk',4);
        msk2 = imerode(msk2,se);
        msk2 = double(logical(msk2));
        MskSet_UNet(:,:,i) = msk2;
    end
end

